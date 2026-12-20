"""Feed exactly six synthetic routes to the C adapter. No display connection."""
import itertools
from portable12 import fixtures, gem11, HERE


def exercise():
    payload=''.join(' '.join(map(str,blob))+' -1\n' for blob in itertools.islice(fixtures(),6))
    return gem11.exercise(True,HERE/'scanout12.c',payload)


if __name__=='__main__':print(exercise(),end='')
