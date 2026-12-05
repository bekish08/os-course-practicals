#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/sendfile.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

typedef enum { MODE_RW, MODE_STDIO, MODE_SYSCALL, MODE_SENDFILE } Mode;

static double seconds(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) return -1.0;
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

static int write_all(int fd, const void *buffer, size_t size, int use_syscall) {
    const unsigned char *p = buffer;
    while (size > 0) {
        ssize_t n = use_syscall ? syscall(SYS_write, fd, p, size) : write(fd, p, size);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (n == 0) { errno = EIO; return -1; }
        p += (size_t)n;
        size -= (size_t)n;
    }
    return 0;
}

static int copy_rw(const char *src, const char *dst, size_t buffer_size,
                   int use_syscall, uint64_t *copied, double *elapsed) {
    int in = open(src, O_RDONLY);
    if (in < 0) { perror("open input"); return -1; }
    int out = open(dst, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (out < 0) { perror("open output"); close(in); return -1; }
    unsigned char *buffer = malloc(buffer_size);
    if (buffer == NULL) { perror("malloc"); close(in); close(out); return -1; }
    double start = seconds();
    for (;;) {
        ssize_t n = read(in, buffer, buffer_size);
        if (n == 0) break;
        if (n < 0) { if (errno == EINTR) continue; perror("read"); goto fail; }
        if (write_all(out, buffer, (size_t)n, use_syscall) != 0) { perror("write"); goto fail; }
        *copied += (uint64_t)n;
    }
    if (close(out) != 0) { perror("close output"); out = -1; goto fail; }
    out = -1;
    *elapsed = seconds() - start;
    free(buffer); close(in);
    return 0;
fail:
    free(buffer); close(in); if (out >= 0) close(out); return -1;
}

static int copy_stdio(const char *src, const char *dst, size_t buffer_size,
                      uint64_t *copied, double *elapsed) {
    FILE *in = fopen(src, "rb");
    if (in == NULL) { perror("fopen input"); return -1; }
    FILE *out = fopen(dst, "wb");
    if (out == NULL) { perror("fopen output"); fclose(in); return -1; }
    unsigned char *buffer = malloc(buffer_size);
    if (buffer == NULL) { perror("malloc"); fclose(in); fclose(out); return -1; }
    double start = seconds();
    for (;;) {
        size_t n = fread(buffer, 1, buffer_size, in);
        if (n > 0) {
            if (fwrite(buffer, 1, n, out) != n) { perror("fwrite"); goto fail; }
            *copied += (uint64_t)n;
        }
        if (n < buffer_size) {
            if (ferror(in)) { perror("fread"); goto fail; }
            break;
        }
    }
    if (fclose(out) != 0) { perror("fclose output"); out = NULL; goto fail; }
    out = NULL;
    *elapsed = seconds() - start;
    free(buffer); fclose(in);
    return 0;
fail:
    free(buffer); fclose(in); if (out != NULL) fclose(out); return -1;
}

static int copy_sendfile(const char *src, const char *dst, uint64_t *copied, double *elapsed) {
    int in = open(src, O_RDONLY);
    if (in < 0) { perror("open input"); return -1; }
    struct stat st;
    if (fstat(in, &st) != 0) { perror("fstat"); close(in); return -1; }
    int out = open(dst, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (out < 0) { perror("open output"); close(in); return -1; }
    off_t offset = 0;
    double start = seconds();
    while (offset < st.st_size) {
        ssize_t n = sendfile(out, in, &offset, (size_t)(st.st_size - offset));
        if (n < 0) { if (errno == EINTR) continue; perror("sendfile"); close(in); close(out); return -1; }
        if (n == 0) break;
        *copied += (uint64_t)n;
    }
    if (close(out) != 0) { perror("close output"); close(in); return -1; }
    *elapsed = seconds() - start;
    close(in);
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 5) {
        fprintf(stderr, "usage: %s readwrite|stdio|syscall|sendfile BUFFER_BYTES INPUT OUTPUT\n", argv[0]);
        return 2;
    }
    Mode mode;
    if (strcmp(argv[1], "readwrite") == 0) mode = MODE_RW;
    else if (strcmp(argv[1], "stdio") == 0) mode = MODE_STDIO;
    else if (strcmp(argv[1], "syscall") == 0) mode = MODE_SYSCALL;
    else if (strcmp(argv[1], "sendfile") == 0) mode = MODE_SENDFILE;
    else { fprintf(stderr, "unknown mode: %s\n", argv[1]); return 2; }
    char *end = NULL;
    errno = 0;
    unsigned long long parsed = strtoull(argv[2], &end, 10);
    if (errno != 0 || end == argv[2] || *end != '\0' || parsed == 0 || parsed > SIZE_MAX) {
        fprintf(stderr, "invalid buffer size: %s\n", argv[2]); return 2;
    }
    size_t buffer_size = (size_t)parsed;
    uint64_t copied = 0;
    double elapsed = 0.0;
    int result;
    if (mode == MODE_RW) result = copy_rw(argv[3], argv[4], buffer_size, 0, &copied, &elapsed);
    else if (mode == MODE_SYSCALL) result = copy_rw(argv[3], argv[4], buffer_size, 1, &copied, &elapsed);
    else if (mode == MODE_STDIO) result = copy_stdio(argv[3], argv[4], buffer_size, &copied, &elapsed);
    else result = copy_sendfile(argv[3], argv[4], &copied, &elapsed);
    if (result != 0) return 1;
    printf("mode=%s buffer=%zu bytes=%" PRIu64 " elapsed_sec=%.6f\n",
           argv[1], buffer_size, copied, elapsed);
    return 0;
}
