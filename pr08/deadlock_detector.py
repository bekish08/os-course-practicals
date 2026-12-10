#!/usr/bin/env python3
"""Build a wait-for graph from acquire/release/wait events and report a cycle."""
import sys

def find_cycle(graph):
    visiting, done, stack = set(), set(), []
    def visit(node):
        if node in visiting:
            i=stack.index(node)
            return stack[i:]+[node]
        if node in done: return None
        visiting.add(node); stack.append(node)
        for nxt in graph.get(node, ()):
            cycle=visit(nxt)
            if cycle: return cycle
        stack.pop(); visiting.remove(node); done.add(node)
        return None
    for node in graph:
        cycle=visit(node)
        if cycle: return cycle
    return None

def main(path):
    owners={}; waits={}; graph={}
    with open(path,encoding='utf-8') as f:
        for line_no,line in enumerate(f,1):
            parts=line.split()
            if not parts or parts[0].startswith('#'): continue
            if len(parts)<3: raise SystemExit(f'line {line_no}: expected OP THREAD RESOURCE')
            op,thread,resource=parts[:3]
            if op=='acquire':
                if resource in owners:
                    waits[thread]=resource; graph[thread]={owners[resource]}
                else: owners[resource]=thread
            elif op=='wait':
                waits[thread]=resource
                if resource in owners: graph[thread]={owners[resource]}
            elif op=='release':
                if owners.get(resource)==thread: del owners[resource]
                waits.pop(thread,None); graph.pop(thread,None)
            else: raise SystemExit(f'line {line_no}: expected acquire/release/wait')
            cycle=find_cycle(graph)
            if cycle:
                print('DEADLOCK CYCLE:', ' -> '.join(cycle))
                print('participants:', ', '.join(dict.fromkeys(cycle[:-1])))
                return
    print('cycle not found')

if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'deadlock.log')
