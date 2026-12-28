"""Inherit a per-file hard cap without imposing global host configuration."""
import os
import resource
import sys

if __name__ == '__main__':
    limit = int(sys.argv[1])
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.execvpe(sys.argv[2], sys.argv[2:], os.environ)
