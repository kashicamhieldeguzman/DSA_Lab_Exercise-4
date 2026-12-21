import math
from flask import Blueprint, render_template, request
from stack import to_value

MAX_ITEMS = 30     # most numbers the page will search at once

#                                               SEARCH ALGORITHMS IMPLEMENTATION



def linear_search(arr, target):
    for i, element in enumerate(arr):
        if element == target:
            return i
    return -1


def binary_search(arr, target, left=0, right=None):
    if right is None:
        right = len(arr) - 1
    while left <= right:
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1


def ternary_search(arr, target, left=0, right=None):
    if right is None:
        right = len(arr) - 1
    if left > right:
        return -1
    mid1 = left + (right - left) // 3
    mid2 = right - (right - left) // 3
    if arr[mid1] == target:
        return mid1
    if arr[mid2] == target:
        return mid2
    if target < arr[mid1]:
        return ternary_search(arr, target, left, mid1 - 1)
    if target > arr[mid2]:
        return ternary_search(arr, target, mid2 + 1, right)
    return ternary_search(arr, target, mid1 + 1, mid2 - 1)


def exponential_search(arr, target):
    n = len(arr)
    if n == 0:
        return -1
    if arr[0] == target:
        return 0
    i = 1
    while i < n and arr[i] <= target:
        i *= 2
    return binary_search(arr, target, i // 2, min(i, n - 1))


def interpolation_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high and arr[low] <= target <= arr[high]:
        if arr[low] == arr[high]:        # avoids dividing by zero
            return low if arr[low] == target else -1
        # linear interpolation formula (int() so decimals still give a valid index)
        pos = low + int((target - arr[low]) * (high - low) / (arr[high] - arr[low]))
        if arr[pos] == target:
            return pos
        elif arr[pos] < target:
            low = pos + 1
        else:
            high = pos - 1
    return -1


def jump_search(arr, target):
    n = len(arr)
    jump = int(math.sqrt(n))
    left, right = 0, 0
    while right < n and arr[right] < target:
        left = right
        right += jump
    # linear search inside the block, including position "right"
    for i in range(left, min(right + 1, n)):
        if arr[i] == target:
            return i
    return -1


#                                               SEARCHING ROUTES (blueprint)

searchalgo_bp = Blueprint('searchalgo', __name__)

# name, function and facts shown on the page, for each button
ALGORITHMS = {
    'linear':        {'name': 'Linear Search',        'function': linear_search,
                      'time': 'O(n)', 'space': 'O(1)', 'needs_sorted': False},
    'binary':        {'name': 'Binary Search',        'function': binary_search,
                      'time': 'O(log n)', 'space': 'O(1)', 'needs_sorted': True},
    'ternary':       {'name': 'Ternary Search',       'function': ternary_search,
                      'time': 'O(log n)', 'space': 'O(log n)', 'needs_sorted': True},
    'exponential':   {'name': 'Exponential Search',   'function': exponential_search,
                      'time': 'O(log n)', 'space': 'O(1)', 'needs_sorted': True},
    'interpolation': {'name': 'Interpolation Search', 'function': interpolation_search,
                      'time': 'O(log log n) average, O(n) worst', 'space': 'O(1)', 'needs_sorted': True},
    'jump':          {'name': 'Jump Search',          'function': jump_search,
                      'time': 'O(sqrt n)', 'space': 'O(1)', 'needs_sorted': True},
}


def parse_numbers(text):
    """Return (numbers, error). Accepts numbers separated by commas or spaces."""
    tokens = text.replace(",", " ").split()
    if not tokens:
        return None, "Type some numbers first, like 5, 3, 8, 1."
    if len(tokens) > MAX_ITEMS:
        return None, f"Too many numbers. Use {MAX_ITEMS} or fewer."

    numbers = []
    for token in tokens:
        value = to_value(token)
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            return None, f'"{token}" is not a number. Use numbers separated by commas.'
        numbers.append(value)
    return numbers, None


@searchalgo_bp.route('/searchalgo', methods=['GET', 'POST'])
def searchalgo():
    numbers_text = '1, 2, 3, 4, 5, 6, 7, 8, 9, 10'
    target_text = '7'
    numbers = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    result = None          # index found, -1 if missing, None before searching
    selected_algorithm = 'linear'
    info = ALGORITHMS['linear']
    error = None

    if request.method == 'POST':
        numbers_text = request.form.get('numbers', '')
        target_text = request.form.get('target', '')
        selected_algorithm = request.form.get('algorithm', 'linear')

        parsed, error = parse_numbers(numbers_text)
        if error is None:
            targets, error = parse_numbers(target_text)
            if error or len(targets) != 1:
                error = "Type exactly one number to search for."
        if error is None and selected_algorithm not in ALGORITHMS:
            error = "Pick a search method."

        if error is None:
            info = ALGORITHMS[selected_algorithm]
            numbers = sorted(parsed) if info['needs_sorted'] else parsed
            result = info['function'](numbers, targets[0])

    return render_template('searchalgo.html',
                           numbers_text=numbers_text,
                           target_text=target_text,
                           numbers=numbers,
                           result=result,
                           info=info,
                           error=error,
                           selected_algorithm=selected_algorithm)


# Your own experiments go here. This block does not run when app.py imports the file.
if __name__ == "__main__":
    data = [1, 2, 3, 5, 8, 9]
    for algorithm in ALGORITHMS.values():
        print(algorithm['name'], algorithm['function'](data, 8))    # 4
