import math
from collections import defaultdict
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from stack import to_value

MAX_NODES = 15          # most vertices the page allows
MAX_VALUE_LENGTH = 7    # longest value that fits inside a drawn vertex

# sizes used to draw the diagram (in pixels)
NODE_R = 28
RING_R = 170
PAD = 24


#                                               GRAPH CLASS IMPLEMENTATION

class Vertex:
    def __init__(self, key):
        self.id = key
        self.connectedTo = {}

    def addNeighbor(self, nbr, weight=0):
        self.connectedTo[nbr] = weight

    def __str__(self):
        return str(self.id) + ' connectedTo: ' + str([x.id for x in self.connectedTo])

    def getConnections(self):
        return self.connectedTo.keys()

    def getId(self):
        return self.id

    def getWeight(self, nbr):
        return self.connectedTo[nbr]


class Graph:
    def __init__(self):
        self.vertList = {}
        self.numVertices = 0

    def addVertex(self, key):
        if key in self.vertList:
            return self.vertList[key]
        self.numVertices = self.numVertices + 1
        newVertex = Vertex(key)
        self.vertList[key] = newVertex
        return newVertex

    def getVertex(self, n):
        if n in self.vertList:
            return self.vertList[n]
        return None

    def __contains__(self, n):
        return n in self.vertList

    def addEdge(self, f, t, weight=0):
        if f not in self.vertList:
            self.addVertex(f)
        if t not in self.vertList:
            self.addVertex(t)
        u_vert = self.vertList[f]
        v_vert = self.vertList[t]
        if v_vert in u_vert.connectedTo:
            return False
        u_vert.addNeighbor(v_vert, weight)
        return True

    def getVertices(self):
        return self.vertList.keys()

    def __iter__(self):
        return iter(self.vertList.values())

    def remove_edge(self, u, v):
        u_vert = self.getVertex(u)
        v_vert = self.getVertex(v)
        if not u_vert or not v_vert or v_vert not in u_vert.connectedTo:
            return False
        del u_vert.connectedTo[v_vert]
        return True

    def remove_vertex(self, key):
        target = self.getVertex(key)
        if not target:
            return False
        del self.vertList[key]
        self.numVertices -= 1
        for vert in self.vertList.values():
            vert.connectedTo.pop(target, None)
        return True

    def clear(self):
        self.vertList.clear()
        self.numVertices = 0

    def generate_edges(self):
        edges = []
        for v in self:
            for w in v.getConnections():
                edges.append((v.getId(), w.getId(), v.getWeight(w)))
        return edges

    def adjacency_dict(self):
        return {
            v.getId(): [(w.getId(), v.getWeight(w)) for w in v.getConnections()]
            for v in self
        }

    def layout(self, found=None):
        return _build_layout(
            vertices=list(self.getVertices()),
            weighted_edges=self.generate_edges(),
            has_edge=lambda a, b: (
                self.getVertex(a) is not None
                and self.getVertex(b) is not None
                and self.getVertex(b) in self.getVertex(a).connectedTo
            ),
            found=found,
        )


#                                               GRAPH DICT IMPLEMENTATION

def generate_edges(graph):
    edges = []
    for node in graph:
        for neighbour in graph[node]:
            edges.append((node, neighbour))
    return edges


def addEdge(graph, u, v):
    graph[u].append(v)


class DictGraphAdapter:
    """Wraps defaultdict(list) + generate_edges/addEdge with edge weights for the UI."""
    def __init__(self):
        self.adj = defaultdict(list)
        self.weights = {}

    def __contains__(self, v):
        return v in self.adj

    def __len__(self):
        return len(self.adj)

    def add_vertex(self, v):
        self.adj[v]

    def add_edge(self, u, v, weight=0):
        self.add_vertex(v)
        if v in self.adj[u]:
            return False
        addEdge(self.adj, u, v)
        self.weights[(u, v)] = weight
        return True

    def remove_edge(self, u, v):
        if u not in self.adj or v not in self.adj[u]:
            return False
        self.adj[u].remove(v)
        self.weights.pop((u, v), None)
        return True

    def remove_vertex(self, v):
        if v not in self.adj:
            return False
        del self.adj[v]
        for nbrs in self.adj.values():
            if v in nbrs:
                nbrs.remove(v)
        self.weights = {
            (a, b): w for (a, b), w in self.weights.items() if a != v and b != v
        }
        return True

    def clear(self):
        self.adj.clear()
        self.weights.clear()

    def generate_edges(self):
        return [(u, v, self.weights.get((u, v), 0)) for u, v in generate_edges(self.adj)]

    def adjacency_dict(self):
        return {
            u: [(v, self.weights.get((u, v), 0)) for v in nbrs]
            for u, nbrs in self.adj.items()
        }

    def layout(self, found=None):
        return _build_layout(
            vertices=list(self.adj.keys()),
            weighted_edges=self.generate_edges(),
            has_edge=lambda a, b: b in self.adj.get(a, []),
            found=found,
        )


#                                               SHARED LAYOUT HELPER

def _build_layout(vertices, weighted_edges, has_edge, found=None):
    if not vertices:
        return None

    centre = PAD + NODE_R + RING_R
    positions, nodes, drawn_edges = {}, [], []
    for i, value in enumerate(vertices):
        angle = 2 * math.pi * i / len(vertices) - math.pi / 2
        x = round(centre + RING_R * math.cos(angle))
        y = round(centre + RING_R * math.sin(angle))
        positions[value] = (x, y)
        nodes.append({
            'value': value,
            'x': x,
            'y': y,
            'found': found is not None and str(value) == found,
        })

    order = list(positions)
    for u, v, weight in weighted_edges:
        two_way = has_edge(u, v) and has_edge(v, u)
        if u == v or (two_way and order.index(u) > order.index(v)):
            continue
        (x1, y1), (x2, y2) = positions[u], positions[v]
        length = math.hypot(x2 - x1, y2 - y1)
        if length == 0:
            continue
        dx, dy = (x2 - x1) / length * NODE_R, (y2 - y1) / length * NODE_R
        sx, sy = x1 + dx, y1 + dy
        ex, ey = x2 - dx, y2 - dy
        drawn_edges.append({
            'x1': sx, 'y1': sy,
            'x2': ex, 'y2': ey,
            'mx': round((sx + ex) / 2, 1),
            'my': round((sy + ey) / 2, 1),
            'weight': weight,
            'arrow': not two_way,
        })

    size = 2 * centre
    return {'nodes': nodes, 'edges': drawn_edges, 'width': size, 'height': size, 'r': NODE_R}


#                                               FLASK BLUEPRINT

graph_bp = Blueprint('graph', __name__)
class_graph = Graph()
dict_graph = DictGraphAdapter()


def current_mode():
    mode = session.get('graph_mode', 'class')
    return mode if mode in ('class', 'dict') else 'class'


def back(**query):
    return redirect(url_for('graph.graph', **query))


def read_value(field, empty_message="Type a value first."):
    text = request.form.get(field, '').strip()
    if text == "":
        return None, empty_message
    if len(text) > MAX_VALUE_LENGTH:
        return None, f"That is too long. Use {MAX_VALUE_LENGTH} characters or fewer."
    value = to_value(text)
    if isinstance(value, float) and not math.isfinite(value):
        value = text
    return value, None


def read_edge():
    u, error_u = read_value('from', "Type the starting node.")
    v, error_v = read_value('to', "Type the ending node.")
    return u, v, error_u or error_v


def read_weight(default=0):
    text = request.form.get('weight', '').strip()
    if text == "":
        return default, None
    value = to_value(text)
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return None, "Weight must be a finite number."
    return value, None


@graph_bp.route('/graph')
def graph():
    mode = current_mode()
    found = request.args.get('found')
    if mode == 'dict':
        layout = dict_graph.layout(found)
        adjacency = dict_graph.adjacency_dict()
        edges = dict_graph.generate_edges()
        size = len(dict_graph)
    else:
        layout = class_graph.layout(found)
        adjacency = class_graph.adjacency_dict()
        edges = class_graph.generate_edges()
        size = class_graph.numVertices

    return render_template(
        'graph.html',
        mode=mode,
        graph=layout,
        adjacency=adjacency,
        edges=edges,
        size=size,
    )


@graph_bp.route('/graph/mode', methods=['POST'])
def graph_mode():
    mode = request.form.get('mode', 'class')
    if mode in ('class', 'dict'):
        session['graph_mode'] = mode
        flash(f"Switched to {'Class (Vertex/Graph)' if mode == 'class' else 'Dictionary (defaultdict(list) + weights)'}.", "success")
    else:
        flash("Unknown graph mode.", "error")
    return back()


@graph_bp.route('/graph/add_vertex', methods=['POST'])
def graph_add_vertex():
    value, error = read_value('value')
    if error:
        flash(error, "error")
        return back()

    mode = current_mode()
    if mode == 'dict':
        if value in dict_graph:
            flash(f'"{value}" is already in the graph.', "error")
        elif len(dict_graph) >= MAX_NODES:
            flash(f"The graph is full ({MAX_NODES} vertices).", "error")
        else:
            dict_graph.add_vertex(value)
            flash(f'Added vertex "{value}".', "success")
    else:
        if value in class_graph:
            flash(f'"{value}" is already in the graph.', "error")
        elif class_graph.numVertices >= MAX_NODES:
            flash(f"The graph is full ({MAX_NODES} vertices).", "error")
        else:
            class_graph.addVertex(value)
            flash(f'Added vertex "{value}".', "success")
    return back()


@graph_bp.route('/graph/add_edge', methods=['POST'])
def graph_add_edge():
    u, v, error = read_edge()
    weight, weight_error = read_weight(default=0)
    error = error or weight_error
    if error:
        flash(error, "error")
        return back()

    mode = current_mode()
    if mode == 'dict':
        if len(set(dict_graph.adj) | {u, v}) > MAX_NODES:
            flash(f"The graph is full ({MAX_NODES} vertices).", "error")
        elif not dict_graph.add_edge(u, v, weight):
            flash("That edge already exists.", "error")
        else:
            flash(f'Added edge "{u}" -> "{v}" (weight {weight}).', "success")
    else:
        if len(set(class_graph.getVertices()) | {u, v}) > MAX_NODES:
            flash(f"The graph is full ({MAX_NODES} vertices).", "error")
        elif not class_graph.addEdge(u, v, weight):
            flash("That edge already exists.", "error")
        else:
            flash(f'Added edge "{u}" -> "{v}" (weight {weight}).', "success")
    return back()


@graph_bp.route('/graph/delete_vertex', methods=['POST'])
def graph_delete_vertex():
    value, error = read_value('value')
    if error:
        flash(error, "error")
        return back()

    mode = current_mode()
    removed = dict_graph.remove_vertex(value) if mode == 'dict' else class_graph.remove_vertex(value)
    if removed:
        flash(f'Deleted vertex "{value}".', "success")
    else:
        flash(f'"{value}" is not in the graph.', "error")
    return back()


@graph_bp.route('/graph/delete_edge', methods=['POST'])
def graph_delete_edge():
    u, v, error = read_edge()
    if error:
        flash(error, "error")
        return back()

    mode = current_mode()
    removed = dict_graph.remove_edge(u, v) if mode == 'dict' else class_graph.remove_edge(u, v)
    if removed:
        flash(f'Deleted edge "{u}" -> "{v}".', "success")
    else:
        flash(f'Edge "{u}" -> "{v}" does not exist.', "error")
    return back()


@graph_bp.route('/graph/search', methods=['POST'])
def graph_search():
    value, error = read_value('value')
    if error:
        flash(error, "error")
        return back()

    exists = (value in dict_graph) if current_mode() == 'dict' else (value in class_graph)
    if not exists:
        flash(f'"{value}" is not in the graph.', "error")
        return back()

    flash(f'Found "{value}"!', "success")
    return back(found=value)


@graph_bp.route('/graph/sample', methods=['POST'])
def graph_sample():
    sample_edges = [
        ('a', 'c', 5),
        ('b', 'c', 2), ('b', 'e', 4),
        ('c', 'a', 1), ('c', 'b', 3), ('c', 'd', 7), ('c', 'e', 6),
        ('d', 'c', 8),
        ('e', 'c', 9), ('e', 'b', 2),
    ]
    if current_mode() == 'dict':
        dict_graph.clear()
        for u, v, w in sample_edges:
            dict_graph.add_edge(u, v, w)
        dict_graph.add_vertex('f')
    else:
        class_graph.clear()
        for u, v, w in sample_edges:
            class_graph.addEdge(u, v, w)
        class_graph.addVertex('f')
    flash("Sample graph loaded.", "success")
    return back()


@graph_bp.route('/graph/clear', methods=['POST'])
def graph_clear():
    if current_mode() == 'dict':
        dict_graph.clear()
    else:
        class_graph.clear()
    flash("Graph cleared.", "success")
    return back()


if __name__ == '__main__':
    g = Graph()
    for i in range(6):
        g.addVertex(i)
    print('Vertices:', list(g.getVertices()))
    g.addEdge(0, 1, 5)
    g.addEdge(0, 5, 2)
    g.addEdge(1, 2, 4)
    g.addEdge(2, 3, 9)
    g.addEdge(3, 4, 7)
    g.addEdge(3, 5, 3)
    g.addEdge(4, 0, 1)
    g.addEdge(5, 4, 8)
    g.addEdge(5, 2, 1)
    print('Directed edges:')
    for v in g:
        for w in v.getConnections():
            print('(%s, %s) weight=%s' % (v.getId(), w.getId(), v.getWeight(w)))

    d = defaultdict(list)
    for u, v in [('a', 'c'), ('b', 'c'), ('b', 'e'), ('c', 'd'), ('c', 'e'), ('c', 'a'), ('c', 'b'), ('e', 'b'), ('d', 'c'), ('e', 'c')]:
        addEdge(d, u, v)
    d['f'] = []
    print('Dictionary representation:', dict(d))
    print('Generated edges:', generate_edges(d))
