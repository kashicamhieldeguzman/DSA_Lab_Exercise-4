// Each search yields one step per check: {at, lo, hi}. It returns the found index or -1.
const SEARCHES = {
    *linear(a, t) {
        for (let i = 0; i < a.length; i++) {
            yield {at: [i], lo: i, hi: a.length - 1};
            if (a[i] === t) return i;
        }
        return -1;
    },
    *binary(a, t, lo = 0, hi = a.length - 1) {
        while (lo <= hi) {
            const mid = Math.floor((lo + hi) / 2);
            yield {at: [mid], lo, hi};
            if (a[mid] === t) return mid;
            if (a[mid] < t) lo = mid + 1; else hi = mid - 1;
        }
        return -1;
    },
    *ternary(a, t) {
        let lo = 0, hi = a.length - 1;
        while (lo <= hi) {
            const third = Math.floor((hi - lo) / 3), m1 = lo + third, m2 = hi - third;
            yield {at: [m1, m2], lo, hi};
            if (a[m1] === t) return m1;
            if (a[m2] === t) return m2;
            if (t < a[m1]) hi = m1 - 1;
            else if (t > a[m2]) lo = m2 + 1;
            else { lo = m1 + 1; hi = m2 - 1; }
        }
        return -1;
    },
    *exponential(a, t) {
        const n = a.length;
        yield {at: [0], lo: 0, hi: n - 1};
        if (a[0] === t) return 0;
        let i = 1;
        while (i < n && a[i] <= t) {
            yield {at: [i], lo: i, hi: n - 1};
            i *= 2;
        }
        return yield* SEARCHES.binary(a, t, Math.floor(i / 2), Math.min(i, n - 1));
    },
    *interpolation(a, t) {
        let lo = 0, hi = a.length - 1;
        while (lo <= hi && a[lo] <= t && t <= a[hi]) {
            const pos = a[lo] === a[hi] ? lo : lo + Math.trunc((t - a[lo]) * (hi - lo) / (a[hi] - a[lo]));
            yield {at: [pos], lo, hi};
            if (a[pos] === t) return pos;
            if (a[pos] < t) lo = pos + 1; else hi = pos - 1;
        }
        return -1;
    },
    *jump(a, t) {
        const n = a.length, size = Math.floor(Math.sqrt(n));
        let left = 0, right = 0;
        while (right < n) {
            yield {at: [right], lo: left, hi: n - 1};
            if (a[right] >= t) break;
            left = right;
            right += size;
        }
        const end = Math.min(right, n - 1);
        for (let i = left; i <= end; i++) {
            yield {at: [i], lo: i, hi: end};
            if (a[i] === t) return i;
        }
        return -1;
    }
};

if (typeof document !== 'undefined') {
    const el = id => document.getElementById(id);

    function init() {
        const stage = el('viz-stage');
        const trail = el('viz-path');
        const numbersInput = el('numbers');
        const targetInput = el('target');
        const algoInput = el('algorithm');
        if (!stage || !trail || !numbersInput || !targetInput || !algoInput) return;

        const buttons = document.querySelectorAll('#form-algo-group .sort-btn-option');
        let data = [], target, steps, timer = null, checks = 0, done = false;
        let path = [];                  // one entry per check: {at: [indexes]}
        let visited = new Map();        // index -> number of the check that looked at it

        function make(tag, className, text) {
            const node = document.createElement(tag);
            if (className) node.className = className;
            if (text !== undefined) node.textContent = text;
            return node;
        }

        // step = the check being made now; found = final result (index, or -1), set when the search ends
        function draw(step, found) {
            stage.replaceChildren(...data.map((v, i) => {
                const slot = make('div', 'path-slot');
                const ended = found !== undefined;
                if (visited.has(i)) slot.classList.add('visited');
                if (step && (i < step.lo || i > step.hi)) slot.classList.add('out');
                if (ended && found !== i) slot.classList.add('out');
                if (step && step.at.includes(i)) slot.classList.add('compare');
                if (found === i) slot.className = 'path-slot found';
                slot.append(make('div', 'path-cell', v), make('div', 'path-idx', i));
                if (visited.has(i)) slot.append(make('div', 'path-badge', visited.get(i)));
                return slot;
            }));
            drawTrail(found);
        }

        function drawTrail(found) {
            const items = [];
            path.forEach((p, n) => {
                if (n) items.push(make('span', 'arrow', '→'));
                const last = n === path.length - 1;
                const cls = 'chip' + (found === undefined ? (last ? ' last' : '') : (last && found !== -1 ? ' hit' : ''));
                items.push(make('span', cls, '#' + (n + 1) + ' index ' + p.at.join(' & ') + ' = ' + p.at.map(i => data[i]).join(' & ')));
            });
            if (found === -1) items.push(make('span', 'arrow', '→'), make('span', 'chip miss', 'not found'));
            if (!items.length) items.push(make('span', 'empty', 'No checks yet.'));
            trail.replaceChildren(...items);
        }

        function pause() {
            clearInterval(timer);
            timer = null;
            el('viz-start').disabled = done;
            el('viz-pause').disabled = true;
            el('viz-step').disabled = done;
        }

        function load() {
            const rawKey = (algoInput.value || 'linear').trim();
            const key = Object.prototype.hasOwnProperty.call(SEARCHES, rawKey) ? rawKey : 'linear';
            algoInput.value = key;

            const parts = numbersInput.value.split(/[\s,]+/).filter(Boolean);
            data = parts.map(Number);
            target = targetInput.value.trim() === '' ? NaN : Number(targetInput.value);
            const valid = data.length > 0 && data.length <= 30 && data.every(Number.isFinite) && Number.isFinite(target);
            if (!valid) data = [];
            if (valid && key !== 'linear') data.sort((x, y) => x - y);
            steps = valid ? SEARCHES[key](data, target) : null;
            checks = 0;
            path = [];
            visited = new Map();
            done = !valid;
            pause();
            draw();
            el('viz-checks').textContent = 0;
            el('viz-status').textContent = valid ? 'Looking for ' + target : 'Enter 1 to 30 numbers and a target.';
            el('viz-note').textContent = key === 'linear' ? 'Checks each number from left to right.' : 'The list is sorted first. Press Start or Step.';
        }

        function advance() {
            if (!steps || done) return;
            const next = steps.next();
            if (next.done) {
                done = true;
                pause();
                draw(null, next.value);
                el('viz-note').textContent = next.value === -1 ? target + ' is not in the list.' : 'Found ' + target + ' at index ' + next.value + '.';
                return;
            }
            checks++;
            path.push({at: next.value.at});
            next.value.at.forEach(i => visited.set(i, checks));
            el('viz-checks').textContent = checks;
            draw(next.value);
            el('viz-note').textContent = 'Checking index ' + next.value.at.join(' and ') + ' (value ' + next.value.at.map(i => data[i]).join(' and ') + ').';
        }

        function start() {
            if (done) return;
            clearInterval(timer);
            timer = setInterval(advance, 1100 - 100 * el('viz-speed').value);
            el('viz-start').disabled = true;
            el('viz-pause').disabled = false;
        }

        function random() {
            const set = new Set();
            while (set.size < Number(el('viz-size').value)) set.add(1 + Math.floor(Math.random() * 99));
            const list = [...set];
            numbersInput.value = list.join(', ');
            targetInput.value = list[Math.floor(Math.random() * list.length)];
            load();
        }

        el('viz-new').onclick = random;
        el('viz-start').onclick = start;
        el('viz-pause').onclick = pause;
        el('viz-step').onclick = () => { pause(); advance(); };
        el('viz-reset').onclick = load;
        el('viz-size').oninput = e => { el('viz-size-label').textContent = e.target.value; random(); };
        el('viz-speed').oninput = e => { el('viz-speed-label').textContent = e.target.value; if (timer) start(); };
        numbersInput.oninput = load;
        targetInput.oninput = load;
        buttons.forEach(btn => btn.onclick = () => {
            buttons.forEach(b => b.classList.toggle('selected', b === btn));
            algoInput.value = btn.dataset.algo;
            load();
        });
        load();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
} else {
    module.exports = SEARCHES;
}
