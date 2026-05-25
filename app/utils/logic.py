import random

def fisher_yates_shuffle(items):
    """
    Shuffles a list in place using the Fisher-Yates algorithm.
    """
    shuffled = list(items)
    n = len(shuffled)
    for i in range(n - 1, 0, -1):
        j = random.randint(0, i)
        shuffled[i], shuffled[j] = shuffled[j], shuffled[i]
    return shuffled
