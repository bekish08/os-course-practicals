#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#define MAX_LINE 4096
#define MAX_TOKENS 256
#define MAX_CMDS 64
#define MAX_JOBS 128
#define MAX_ARGS 128

typedef struct { char *argv[MAX_ARGS]; char *input; char *output; } Command;
typedef struct { pid_t pgid; char *line; bool stopped; } Job;

static Job jobs[MAX_JOBS];
static size_t njobs;
static volatile sig_atomic_t got_sigchld;
static int interactive;
static pid_t shell_pgid;
static int last_status;

static void on_sigchld(int sig) { (void)sig; got_sigchld = 1; }

static void free_jobs(void) {
    for (size_t i = 0; i < njobs; ++i) free(jobs[i].line);
    njobs = 0;
}

static void add_job(pid_t pgid, const char *line, bool stopped) {
    if (njobs == MAX_JOBS) { fprintf(stderr, "myshell: too many jobs\n"); return; }
    jobs[njobs].pgid = pgid;
    jobs[njobs].line = strdup(line);
    jobs[njobs].stopped = stopped;
    if (!jobs[njobs].line) { perror("strdup"); exit(1); }
    printf("[%zu] %d\n", njobs + 1, (int)pgid);
    ++njobs;
}

static void reap_jobs(bool announce) {
    got_sigchld = 0;
    for (size_t i = 0; i < njobs;) {
        int status;
        pid_t p;
        bool remove = false;
        while ((p = waitpid(-jobs[i].pgid, &status, WNOHANG | WUNTRACED | WCONTINUED)) > 0) {
            if (WIFSTOPPED(status)) {
                jobs[i].stopped = true;
                if (announce) fprintf(stderr, "[%zu] stopped %s\n", i + 1, jobs[i].line);
            } else if (WIFCONTINUED(status)) {
                jobs[i].stopped = false;
            }
        }
        if (p < 0 && errno == ECHILD) remove = true;
        if (remove) {
            if (announce) fprintf(stderr, "[%zu] done %s\n", i + 1, jobs[i].line);
            free(jobs[i].line);
            jobs[i] = jobs[--njobs];
        } else ++i;
    }
}

static void remove_job(size_t i) {
    free(jobs[i].line);
    jobs[i] = jobs[--njobs];
}

static int tokenize(const char *line, char **out, size_t *count) {
    size_t n = 0, i = 0, len = strlen(line);
    while (i < len) {
        while (i < len && isspace((unsigned char)line[i])) ++i;
        if (i == len) break;
        if (n == MAX_TOKENS - 1) { fprintf(stderr, "myshell: too many tokens\n"); return -1; }
        if (strchr("|<>&", line[i])) {
            out[n++] = strndup(line + i, 1);
            ++i;
            continue;
        }
        char word[MAX_LINE]; size_t w = 0; char quote = 0;
        while (i < len) {
            char c = line[i];
            if (quote) {
                if (c == quote) { quote = 0; ++i; }
                else if (c == '\\' && quote == '"' && i + 1 < len) { word[w++] = line[i + 1]; i += 2; }
                else { word[w++] = c; ++i; }
            } else if (c == '\'' || c == '"') { quote = c; ++i; }
            else if (c == '\\' && i + 1 < len) { word[w++] = line[i + 1]; i += 2; }
            else if (isspace((unsigned char)c) || strchr("|<>&", c)) break;
            else { word[w++] = c; ++i; }
            if (w + 1 >= sizeof word) { fprintf(stderr, "myshell: word too long\n"); return -1; }
        }
        if (quote) { fprintf(stderr, "myshell: unmatched quote\n"); return -1; }
        word[w] = '\0';
        out[n++] = strdup(word);
        if (i < len && strchr("|<>&", line[i])) continue;
    }
    out[n] = NULL; *count = n; return 0;
}

static void free_tokens(char **tokens, size_t n) {
    for (size_t i = 0; i < n; ++i) free(tokens[i]);
}

static int parse(char **tokens, size_t nt, Command *cmds, size_t *ncmd, bool *background) {
    size_t ci = 0, ai = 0;
    memset(cmds, 0, sizeof(Command) * MAX_CMDS);
    *background = false;
    if (!nt) { *ncmd = 0; return 0; }
    for (size_t i = 0; i < nt; ++i) {
        char *t = tokens[i];
        if (strcmp(t, "|") == 0) {
            if (!ai || ci + 1 >= MAX_CMDS) { fprintf(stderr, "myshell: invalid pipeline\n"); return -1; }
            cmds[ci].argv[ai] = NULL; ++ci; ai = 0;
        } else if (strcmp(t, "<") == 0 || strcmp(t, ">") == 0) {
            if (i + 1 >= nt || strchr("|<>&", tokens[i + 1][0])) { fprintf(stderr, "myshell: missing redirection path\n"); return -1; }
            char **slot = t[0] == '<' ? &cmds[ci].input : &cmds[ci].output;
            if (*slot) { fprintf(stderr, "myshell: duplicate redirection\n"); return -1; }
            *slot = tokens[++i];
        } else if (strcmp(t, "&") == 0) {
            if (i != nt - 1) { fprintf(stderr, "myshell: '&' must be last\n"); return -1; }
            *background = true;
        } else {
            if (ai >= MAX_ARGS - 1) { fprintf(stderr, "myshell: too many arguments\n"); return -1; }
            cmds[ci].argv[ai++] = t;
        }
    }
    if (!ai) { fprintf(stderr, "myshell: incomplete command\n"); return -1; }
    cmds[ci].argv[ai] = NULL; *ncmd = ci + 1; return 0;
}

static int wait_foreground(pid_t pgid, const char *line, bool already_job) {
    int stopped = 0;
    if (interactive) tcsetpgrp(STDIN_FILENO, pgid);
    for (;;) {
        int status;
        pid_t p = waitpid(-pgid, &status, WUNTRACED);
        if (p < 0) {
            if (errno == EINTR) continue;
            if (errno == ECHILD) break;
            perror("waitpid"); break;
        }
        if (WIFSTOPPED(status)) { stopped = 1; break; }
    }
    if (interactive) tcsetpgrp(STDIN_FILENO, shell_pgid);
    last_status = 0;
    if (stopped) {
        if (already_job) {
            for (size_t i = 0; i < njobs; ++i) if (jobs[i].pgid == pgid) jobs[i].stopped = true;
        } else add_job(pgid, line, true);
        last_status = 128 + SIGTSTP;
    } else if (already_job) {
        for (size_t i = 0; i < njobs; ++i) if (jobs[i].pgid == pgid) { remove_job(i); break; }
    }
    return last_status;
}

static int open_redirects(const Command *cmd) {
    if (cmd->input) {
        int fd = open(cmd->input, O_RDONLY);
        if (fd < 0) { perror(cmd->input); return -1; }
        if (dup2(fd, STDIN_FILENO) < 0) { perror("dup2"); close(fd); return -1; }
        close(fd);
    }
    if (cmd->output) {
        int fd = open(cmd->output, O_WRONLY | O_CREAT | O_TRUNC, 0666);
        if (fd < 0) { perror(cmd->output); return -1; }
        if (dup2(fd, STDOUT_FILENO) < 0) { perror("dup2"); close(fd); return -1; }
        close(fd);
    }
    return 0;
}

static int builtin(Command *cmd) {
    char **a = cmd->argv;
    if (strcmp(a[0], "cd") == 0) {
        const char *path = a[1] ? a[1] : getenv("HOME");
        if (!path || chdir(path) < 0) { perror("cd"); return 1; }
        return 0;
    }
    if (strcmp(a[0], "exit") == 0) return 99;
    if (strcmp(a[0], "jobs") == 0) {
        reap_jobs(false);
        for (size_t i = 0; i < njobs; ++i) printf("[%zu] %s %s\n", i + 1, jobs[i].stopped ? "Stopped" : "Running", jobs[i].line);
        return 0;
    }
    if (strcmp(a[0], "fg") == 0) {
        if (!njobs) { fprintf(stderr, "fg: no current job\n"); return 1; }
        char *end; long jobno = a[1] ? strtol(a[1], &end, 10) : (long)njobs;
        if (a[1] && (*end || jobno < 1 || (size_t)jobno > njobs)) { fprintf(stderr, "fg: invalid job number\n"); return 1; }
        size_t i = (size_t)jobno - 1; pid_t pgid = jobs[i].pgid;
        printf("%s\n", jobs[i].line);
        if (kill(-pgid, SIGCONT) < 0 && errno != ESRCH) { perror("fg"); return 1; }
        jobs[i].stopped = false;
        return wait_foreground(pgid, jobs[i].line, true);
    }
    return -1;
}

static int run_line(char *line) {
    char *tokens[MAX_TOKENS]; size_t nt, ncmd; bool background;
    if (tokenize(line, tokens, &nt) < 0) return 2;
    Command cmds[MAX_CMDS];
    if (parse(tokens, nt, cmds, &ncmd, &background) < 0) { free_tokens(tokens, nt); return 2; }
    if (!ncmd) { free_tokens(tokens, nt); return 0; }
    if (ncmd == 1 && !background) {
        int b = builtin(&cmds[0]);
        if (b >= 0) { free_tokens(tokens, nt); return b; }
    }
    int pipes[MAX_CMDS - 1][2];
    for (size_t i = 0; i + 1 < ncmd; ++i) if (pipe(pipes[i]) < 0) { perror("pipe"); free_tokens(tokens, nt); return 1; }
    pid_t pgid = 0;
    for (size_t i = 0; i < ncmd; ++i) {
        pid_t pid = fork();
        if (pid < 0) { perror("fork"); break; }
        if (pid == 0) {
            signal(SIGINT, SIG_DFL); signal(SIGQUIT, SIG_DFL); signal(SIGTSTP, SIG_DFL); signal(SIGCHLD, SIG_DFL);
            pid_t child_group = pgid ? pgid : getpid(); setpgid(0, child_group);
            if (i > 0) dup2(pipes[i - 1][0], STDIN_FILENO);
            if (i + 1 < ncmd) dup2(pipes[i][1], STDOUT_FILENO);
            for (size_t j = 0; j + 1 < ncmd; ++j) { close(pipes[j][0]); close(pipes[j][1]); }
            if (open_redirects(&cmds[i]) < 0) _exit(126);
            if (cmds[i].argv[0] && (strcmp(cmds[i].argv[0], "cd") == 0 || strcmp(cmds[i].argv[0], "exit") == 0 || strcmp(cmds[i].argv[0], "jobs") == 0 || strcmp(cmds[i].argv[0], "fg") == 0)) {
                fprintf(stderr, "myshell: builtin not allowed in pipeline/background\n"); _exit(2);
            }
            execvp(cmds[i].argv[0], cmds[i].argv);
            fprintf(stderr, "myshell: %s: %s\n", cmds[i].argv[0], strerror(errno)); _exit(errno == ENOENT ? 127 : 126);
        }
        if (!pgid) pgid = pid;
        setpgid(pid, pgid);
    }
    for (size_t i = 0; i + 1 < ncmd; ++i) { close(pipes[i][0]); close(pipes[i][1]); }
    free_tokens(tokens, nt);
    if (!pgid) return 1;
    if (background) { add_job(pgid, line, false); return 0; }
    return wait_foreground(pgid, line, false);
}

static void init_shell(void) {
    interactive = isatty(STDIN_FILENO);
    if (interactive) {
        while (tcgetpgrp(STDIN_FILENO) != (shell_pgid = getpgrp())) kill(-shell_pgid, SIGTTIN);
        shell_pgid = getpid();
        if (setpgid(shell_pgid, shell_pgid) < 0 && errno != EACCES) perror("setpgid");
        tcsetpgrp(STDIN_FILENO, shell_pgid);
        signal(SIGINT, SIG_IGN); signal(SIGQUIT, SIG_IGN); signal(SIGTSTP, SIG_IGN); signal(SIGTTIN, SIG_IGN); signal(SIGTTOU, SIG_IGN);
    }
    struct sigaction sa = {0}; sa.sa_handler = on_sigchld; sigemptyset(&sa.sa_mask); sa.sa_flags = 0;
    if (sigaction(SIGCHLD, &sa, NULL) < 0) perror("sigaction");
}

int main(void) {
    init_shell();
    char *line = NULL; size_t cap = 0;
    for (;;) {
        if (got_sigchld) reap_jobs(true);
        if (interactive) { printf("myshell:%s$ ", getcwd(NULL, 0)); fflush(stdout); }
        errno = 0;
        ssize_t n = getline(&line, &cap, stdin);
        if (n < 0) {
            if (errno == EINTR) { clearerr(stdin); continue; }
            putchar('\n'); break;
        }
        if ((size_t)n > MAX_LINE) { fprintf(stderr, "myshell: line too long\n"); continue; }
        while (n > 0 && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = '\0';
        char *copy = strdup(line);
        if (!copy) { perror("strdup"); break; }
        int result = run_line(copy);
        if (result == 99) { free(copy); break; }
        last_status = result;
        free(copy);
    }
    free(line);
    for (size_t i = 0; i < njobs; ++i) kill(-jobs[i].pgid, SIGTERM);
    for (size_t i = 0; i < njobs; ++i) { int status; while (waitpid(-jobs[i].pgid, &status, 0) > 0 || errno == EINTR) {} }
    free_jobs();
    return last_status;
}
