"""Independent calendar probe, shared by single and batched trials."""
import random


def probe_round(setting, seed, total):
    # A single integer is the default. A pair optionally chooses a round
    # independently of mining, reproducibly, once per trial (not per retry).
    if type(setting) is int:
        low = high = setting
    elif isinstance(setting, list) and len(setting) == 2 and all(type(x) is int for x in setting):
        low, high = setting
    else:
        raise ValueError('premining_target_round must be an integer or [first, last]')
    if not 1 <= low <= high < total:
        raise ValueError('Expected 1 <= first <= last < total_round')
    if low == high:
        return low
    return random.Random(f'calendar:{seed}').randint(low, high)
