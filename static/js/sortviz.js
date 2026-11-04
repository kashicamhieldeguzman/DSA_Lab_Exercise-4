document.addEventListener('DOMContentLoaded', function () {
    'use strict';

    // If anything in this file crashes, say so in the status line instead of failing silently.
    if (typeof window !== 'undefined' && window.addEventListener) {
        window.addEventListener('error', function (e) {
            var status = document.getElementById('viz-status');
            if (status && e.filename && e.filename.indexOf('sortviz') !== -1) {
                status.textContent = 'Visualizer error: ' + e.message;
            }
        });
    }

    // ---------------------------------------------------------------------
    // Algorithms
    // ---------------------------------------------------------------------
    var ALGORITHMS = {

        bubble: function* (a) {
            var n = a.length;
            for (var i = 0; i < n - 1; i++) {
                for (var j = 0; j < n - 1 - i; j++) {
                    yield { type: 'compare', i: j, j: j + 1 };
                    if (a[j] > a[j + 1]) yield { type: 'swap', i: j, j: j + 1 };
                }
                yield { type: 'sorted', i: n - 1 - i };
            }
        },

        selection: function* (a) {
            var n = a.length;
            for (var i = 0; i < n - 1; i++) {
                var m = i;
                yield { type: 'pivot', i: m };
                for (var j = i + 1; j < n; j++) {
                    yield { type: 'compare', i: j, j: m };
                    if (a[j] < a[m]) {
                        m = j;
                        yield { type: 'pivot', i: m };
                    }
                }
                if (m !== i) yield { type: 'swap', i: i, j: m };
                yield { type: 'pivot', i: -1 };
                yield { type: 'sorted', i: i };
            }
        },

        insertion: function* (a) {
            var n = a.length;
            for (var i = 1; i < n; i++) {
                var j = i;
                yield { type: 'pivot', i: j };
                while (j > 0) {
                    yield { type: 'compare', i: j - 1, j: j };
                    if (a[j - 1] > a[j]) {
                        yield { type: 'swap', i: j - 1, j: j };
                        j--;
                        yield { type: 'pivot', i: j };
                    } else {
                        break;
                    }
                }
            }
            yield { type: 'pivot', i: -1 };
        },

        merge: function* (a) {
            function* mergeRange(lo, mid, hi) {
                yield { type: 'range', lo: lo, hi: hi };
                var aux = a.slice(lo, hi + 1);
                yield { type: 'aux', lo: lo, values: aux.slice() };
                var i = lo, j = mid + 1;
                for (var k = lo; k <= hi; k++) {
                    var takeLeft;
                    if (j > hi) {
                        takeLeft = true;
                    } else if (i > mid) {
                        takeLeft = false;
                    } else {
                        yield { type: 'compare', i: i, j: j, aux: true };
                        takeLeft = aux[i - lo] <= aux[j - lo];
                    }
                    var from = takeLeft ? i : j;
                    yield { type: 'write', i: k, value: aux[from - lo], from: from };
                    if (takeLeft) i++; else j++;
                }
                yield { type: 'aux', lo: 0, values: null };
                yield { type: 'range', lo: -1, hi: -1 };
            }

            function* sortRange(lo, hi) {
                if (lo >= hi) return;
                var mid = Math.floor((lo + hi) / 2);
                yield* sortRange(lo, mid);
                yield* sortRange(mid + 1, hi);
                yield* mergeRange(lo, mid, hi);
            }

            yield* sortRange(0, a.length - 1);
        },

        quick: function* (a) {
            function* sortRange(lo, hi) {
                if (lo > hi) return;
                if (lo === hi) {
                    yield { type: 'sorted', i: lo };
                    return;
                }
                var pivot = a[hi];
                yield { type: 'pivot', i: hi };
                var i = lo;
                for (var j = lo; j < hi; j++) {
                    yield { type: 'compare', i: j, j: hi };
                    if (a[j] < pivot) {
                        if (i !== j) yield { type: 'swap', i: i, j: j };
                        i++;
                    }
                }
                if (i !== hi) yield { type: 'swap', i: i, j: hi };
                yield { type: 'pivot', i: -1 };
                yield { type: 'sorted', i: i };
                yield* sortRange(lo, i - 1);
                yield* sortRange(i + 1, hi);
            }

            yield* sortRange(0, a.length - 1);
        }
    };

    var INFO = {
        bubble:    { text: 'Compares neighbours and swaps them when they are out of order.', time: 'O(n^2)' },
        selection: { text: 'Finds the smallest value in the unsorted part and swaps it into place.', time: 'O(n^2)' },
        insertion: { text: 'Takes the next value and moves it left until it sits in the right spot.', time: 'O(n^2), best O(n)' },
        merge:     { text: 'Splits the array in half, sorts each half, then merges them using a temporary copy.', time: 'O(n log n)' },
        quick:     { text: 'Uses the last value as the pivot, moves smaller values to its left, then sorts each side.', time: 'O(n log n)' }
    };

    var VISIBLE = { compare: true, swap: true, write: true };

    // ---------------------------------------------------------------------
    // Model
    // ---------------------------------------------------------------------
    function createModel(initial, algorithm) {
        var values = initial.slice();
        var gen = ALGORITHMS[algorithm](values);

        var m = {
            values: values,
            sorted: values.map(function () { return false; }),
            pivot: -1,
            compare: [],
            write: [],
            auxCompare: [],
            range: null,
            aux: null,
            comparisons: 0,
            moves: 0,
            status: '',
            done: false
        };

        function apply(ev) {
            switch (ev.type) {
                case 'compare':
                    m.comparisons++;
                    if (ev.aux && m.aux) {
                        m.auxCompare = [ev.i, ev.j];
                        m.status = 'Comparing ' + m.aux.values[ev.i - m.aux.lo] + ' and ' + m.aux.values[ev.j - m.aux.lo];
                    } else {
                        m.compare = [ev.i, ev.j];
                        m.status = 'Comparing ' + values[ev.i] + ' and ' + values[ev.j];
                    }
                    break;
                case 'swap':
                    m.status = 'Swapping ' + values[ev.i] + ' and ' + values[ev.j];
                    var t = values[ev.i];
                    values[ev.i] = values[ev.j];
                    values[ev.j] = t;
                    m.moves++;
                    m.write = [ev.i, ev.j];
                    break;
                case 'write':
                    values[ev.i] = ev.value;
                    m.moves++;
                    m.write = [ev.i];
                    if (m.aux && ev.from !== undefined) m.aux.taken[ev.from - m.aux.lo] = true;
                    m.status = 'Placing ' + ev.value + ' at position ' + (ev.i + 1);
                    break;
                case 'pivot':
                    m.pivot = ev.i;
                    break;
                case 'sorted':
                    m.sorted[ev.i] = true;
                    break;
                case 'aux':
                    m.aux = ev.values ? {
                        lo: ev.lo,
                        values: ev.values,
                        taken: ev.values.map(function () { return false; })
                    } : null;
                    break;
                case 'range':
                    m.range = ev.lo >= 0 ? [ev.lo, ev.hi] : null;
                    break;
            }
        }

        function finish() {
            for (var k = 0; k < m.sorted.length; k++) m.sorted[k] = true;
            m.pivot = -1;
            m.compare = [];
            m.write = [];
            m.auxCompare = [];
            m.range = null;
            m.aux = null;
            m.done = true;
            m.status = 'Sorted!';
        }

        m.step = function () {
            if (m.done) return false;
            m.compare = [];
            m.write = [];
            m.auxCompare = [];
            while (true) {
                var r = gen.next();
                if (r.done) {
                    finish();
                    return false;
                }
                apply(r.value);
                if (VISIBLE[r.value.type]) return true;
            }
        };

        return m;
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { ALGORITHMS: ALGORITHMS, INFO: INFO, createModel: createModel };
    }
    if (typeof document === 'undefined') return;

    // ---------------------------------------------------------------------
    // The page
    // ---------------------------------------------------------------------
    var root = document.getElementById('sort-viz');
    if (!root) return;

    function el(id) { return root.querySelector('#' + id); }

    var stage = el('viz-stage');
    var auxWrap = el('viz-aux-wrap');
    var auxStage = el('viz-aux');
    var sizeSlider = el('viz-size');
    var sizeLabel = el('viz-size-label');
    var speedSlider = el('viz-speed');
    var speedLabel = el('viz-speed-label');
    var btnNew = el('viz-new');
    var btnStart = el('viz-start');
    var btnPause = el('viz-pause');
    var btnStep = el('viz-step');
    var btnReset = el('viz-reset');
    var noteEl = el('viz-note');
    var statusEl = el('viz-status');
    var comparesEl = el('viz-compares');
    var movesEl = el('viz-moves');
    var algoButtons = root.querySelectorAll('[data-algo]');

    var DELAYS = [800, 500, 300, 180, 100, 60, 35, 20, 10, 4];

    var algorithm = 'bubble';
    var initial = [];
    var model = null;
    var state = 'idle';
    var timer = null;
    var bars = [];
    var auxBars = [];
    var showLabels = false;
    var scaleMin = 0;
    var scaleMax = 1;
    var idleStatus = 'Click "Load into Visualizer & Sort" to view and animate.';

    function randomArray(n) {
        var list = [];
        for (var k = 1; k <= n; k++) list.push(k);
        for (var i = n - 1; i > 0; i--) {
            var j = Math.floor(Math.random() * (i + 1));
            var t = list[i];
            list[i] = list[j];
            list[j] = t;
        }
        return list;
    }

    function heightOf(v) {
        var span = scaleMax - scaleMin;
        if (span === 0) return 60;
        return 10 + 90 * (v - scaleMin) / span;
    }

    function buildBars() {
        stage.innerHTML = '';
        auxStage.innerHTML = '';
        bars = [];
        auxBars = [];

        var longest = 0;
        for (var k = 0; k < initial.length; k++) longest = Math.max(longest, String(initial[k]).length);
        showLabels = initial.length <= 50 && longest <= 5;

        for (var i = 0; i < initial.length; i++) {
            var bar = document.createElement('div');
            bar.className = 'viz-bar';
            if (showLabels) {
                var label = document.createElement('span');
                label.className = 'viz-val';
                bar.appendChild(label);
            }
            stage.appendChild(bar);
            bars.push(bar);

            var abar = document.createElement('div');
            abar.className = 'viz-abar';
            auxStage.appendChild(abar);
            auxBars.push(abar);
        }
    }

    function idleView() {
        return { values: initial, sorted: [], pivot: -1, compare: [], write: [], auxCompare: [],
                 range: null, aux: null, comparisons: 0, moves: 0, status: idleStatus };
    }

    function render() {
        var view = model || idleView();

        for (var k = 0; k < bars.length; k++) {
            var bar = bars[k];
            bar.style.height = heightOf(view.values[k]) + '%';
            var cls = 'viz-bar';
            if (view.write.indexOf(k) !== -1) cls += ' write';
            else if (view.compare.indexOf(k) !== -1) cls += ' compare';
            else if (view.pivot === k) cls += ' pivot';
            else if (view.sorted[k]) cls += ' sorted';
            if (view.range && k >= view.range[0] && k <= view.range[1]) cls += ' inrange';
            bar.className = cls;
            if (showLabels) bar.firstChild.textContent = view.values[k];
        }

        auxWrap.hidden = algorithm !== 'merge';
        if (algorithm === 'merge') {
            for (var q = 0; q < auxBars.length; q++) {
                var abar = auxBars[q];
                var aux = view.aux;
                if (aux && q >= aux.lo && q < aux.lo + aux.values.length) {
                    abar.style.visibility = 'visible';
                    abar.style.height = heightOf(aux.values[q - aux.lo]) + '%';
                    var acls = 'viz-abar';
                    if (view.auxCompare.indexOf(q) !== -1) acls += ' compare';
                    if (aux.taken[q - aux.lo]) acls += ' taken';
                    abar.className = acls;
                } else {
                    abar.style.visibility = 'hidden';
                }
            }
        }

        statusEl.textContent = view.status || idleStatus;
        comparesEl.textContent = view.comparisons;
        movesEl.textContent = view.moves;
    }

    function updateButtons() {
        var running = state === 'running';
        var locked = running || state === 'paused';

        btnStart.disabled = locked;
        btnPause.disabled = !locked;
        btnPause.textContent = state === 'paused' ? 'Resume' : 'Pause';
        btnStep.disabled = running || state === 'done';
        btnReset.disabled = state === 'idle';
        btnNew.disabled = locked;
        sizeSlider.disabled = locked;
    }

    function setState(next) {
        state = next;
        updateButtons();
    }

    function stop() {
        if (timer !== null) clearTimeout(timer);
        timer = null;
    }

    function setArray(values) {
        stop();
        initial = values.slice();
        scaleMin = Math.min.apply(null, initial);
        scaleMax = Math.max.apply(null, initial);
        model = null;
        buildBars();
        setState('idle');
        render();
    }

    function showAlgorithm() {
        if (INFO[algorithm]) {
            noteEl.textContent = INFO[algorithm].text + ' Time: ' + INFO[algorithm].time + '.';
        }
    }

    function tick() {
        timer = null;
        if (state !== 'running') return;
        var more = model.step();
        render();
        if (!more) {
            setState('done');
            return;
        }
        timer = setTimeout(tick, DELAYS[Number(speedSlider.value) - 1]);
    }

    function start() {
        if (state === 'running' || state === 'paused') return;
        model = createModel(initial, algorithm);
        setState('running');
        render();
        tick();
    }

    function togglePause() {
        if (state === 'running') {
            stop();
            setState('paused');
        } else if (state === 'paused') {
            setState('running');
            tick();
        }
    }

    function stepOnce() {
        if (state === 'running' || state === 'done') return;
        if (!model) model = createModel(initial, algorithm);
        var more = model.step();
        render();
        setState(more ? 'paused' : 'done');
    }

    function reset() {
        stop();
        model = null;
        setState('idle');
        render();
    }

    function chooseAlgorithm(key) {
        if (state === 'running' || state === 'paused') return;
        algorithm = key;
        model = null;
        showAlgorithm();
        setState('idle');
        render();
    }

    function newArray() {
        var n = Number(sizeSlider.value);
        sizeLabel.textContent = n;
        idleStatus = 'Random array generated. Press Start.';
        setArray(randomArray(n));
    }

    // Listen for custom algorithm changes from the form buttons
    document.addEventListener('algoChange', function (e) {
        chooseAlgorithm(e.detail);
    });

    // Read the algorithm selected from Flask data attribute on load
    var serverAlgo = root.getAttribute('data-selected-algo');
    if (serverAlgo && ALGORITHMS[serverAlgo]) {
        algorithm = serverAlgo;
        showAlgorithm();
    }

    btnNew.addEventListener('click', newArray);
    btnStart.addEventListener('click', start);
    btnPause.addEventListener('click', togglePause);
    btnStep.addEventListener('click', stepOnce);
    btnReset.addEventListener('click', reset);
    sizeSlider.addEventListener('input', function () {
        if (state === 'running' || state === 'paused') return;
        newArray();
    });
    speedSlider.addEventListener('input', function () {
        speedLabel.textContent = speedSlider.value;
    });

    var typed = [];
    try { typed = JSON.parse(root.getAttribute('data-numbers') || '[]'); } catch (e) { typed = []; }

    speedLabel.textContent = speedSlider.value;
    showAlgorithm();
    if (Array.isArray(typed) && typed.length >= 2 && typed.every(function (v) { return typeof v === 'number' && isFinite(v); })) {
        sizeLabel.textContent = typed.length;
        idleStatus = 'Your numbers are loaded. Press Start.';
        setArray(typed);
    } else {
        newArray();
    }
});