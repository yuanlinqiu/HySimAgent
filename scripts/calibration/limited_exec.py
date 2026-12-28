"""Apply inherited file limits before any model process or descendant can write."""
import os
import resource
import sys


if __name__ == '__main__':
    maximum = int(sys.argv[1])
    resource.setrlimit(resource.RLIMIT_FSIZE, (maximum, maximum))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.execvpe(sys.argv[2], sys.argv[2:], os.environ)
