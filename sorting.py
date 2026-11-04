import math
from flask import Blueprint, render_template, request
from stack import to_value

MAX_ITEMS = 30     # most numbers the page will sort at once

#                                               SORTING IMPLEMENTATION
#                                                Code from coddy.tech

def bubble_sort(a):
    n = len(a)
    for i in range(n - 1):
        for j in range(n - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
        # a[n-1-i] is now in place
    return a


def selection_sort(a):
    n = len(a)
    for i in range(n - 1):
        m = i
        for j in range(i + 1, n):
            if a[j] < a[m]:
                m = j
        a[i], a[m] = a[m], a[i]
    return a


def insertion_sort(a):
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a


def merge(a, lo, mid, hi):
    aux = a[lo:hi + 1]
    i, j, k = lo, mid + 1, lo
    while k <= hi:
        if j > hi or (i <= mid and aux[i - lo] <= aux[j - lo]):
            a[k] = aux[i - lo]
            i += 1
        else:
            a[k] = aux[j - lo]
            j += 1
        k += 1


def merge_sort(a, lo=0, hi=None):
    """Split the list in half, sort each half, then merge them (this was missing)."""
    if hi is None:
        hi = len(a) - 1
    if lo >= hi:
        return a
    mid = (lo + hi) // 2
    merge_sort(a, lo, mid)
    merge_sort(a, mid + 1, hi)
    merge(a, lo, mid, hi)
    return a


def quicksort(a, lo=0, hi=None):
    if hi is None:
        hi = len(a) - 1
    if lo >= hi:
        return a
    pivot = a[hi]
    i = lo
    for j in range(lo, hi):
        if a[j] < pivot:
            a[i], a[j] = a[j], a[i]
            i += 1
    a[i], a[hi] = a[hi], a[i]
    quicksort(a, lo, i - 1)
    quicksort(a, i + 1, hi)
    return a


#                                               SORTING ROUTES (blueprint)

sorting_bp = Blueprint('sorting', __name__)   # app.py registers this

# name, function and facts shown on the page, for each button
ALGORITHMS = {
    'bubble':    {'name': 'Bubble Sort',    'function': bubble_sort,
                  'time': 'O(n^2)', 'space': 'O(1)', 'stable': 'Yes'},
    'selection': {'name': 'Selection Sort', 'function': selection_sort,
                  'time': 'O(n^2)', 'space': 'O(1)', 'stable': 'No'},
    'insertion': {'name': 'Insertion Sort', 'function': insertion_sort,
                  'time': 'O(n^2), best O(n)', 'space': 'O(1)', 'stable': 'Yes'},
    'merge':     {'name': 'Merge Sort',     'function': merge_sort,
                  'time': 'O(n log n)', 'space': 'O(n)', 'stable': 'Yes'},
    'quick':     {'name': 'Quick Sort',     'function': quicksort,
                  'time': 'O(n log n) average, O(n^2) worst', 'space': 'O(log n)', 'stable': 'No'},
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


@sorting_bp.route('/sorting', methods=['GET', 'POST'])
def sorting():
    numbers_text = '5, 3, 8, 1, 9, 2, 7, 4, 10, 6'
    original = [5, 3, 8, 1, 9, 2, 7, 4, 10, 6]
    result = None
    selected_algorithm = 'bubble'
    info = ALGORITHMS['bubble']
    error = None

    if request.method == 'POST':
        numbers_text = request.form.get('numbers', '')
        selected_algorithm = request.form.get('algorithm', 'bubble')
        
        numbers, error = parse_numbers(numbers_text)
        if error is None and selected_algorithm not in ALGORITHMS:
            error = "Pick a sorting method."

        if error is None:
            info = ALGORITHMS[selected_algorithm]
            original = numbers
            result = info['function'](numbers.copy())

    return render_template('sorting.html',
                           numbers_text=numbers_text,
                           original=original,
                           result=result,
                           info=info,
                           error=error,
                           selected_algorithm=selected_algorithm)


# Your own experiments go here. This block does not run when app.py imports the file.
if __name__ == "__main__":
    data = [5, 3, 8, 1, 9, 2]
    print(bubble_sort(data.copy()))       # [1, 2, 3, 5, 8, 9]
    print(selection_sort(data.copy()))
    print(insertion_sort(data.copy()))
    print(merge_sort(data.copy()))
    print(quicksort(data.copy()))