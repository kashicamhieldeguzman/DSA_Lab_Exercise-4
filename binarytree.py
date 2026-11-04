import math
from flask import Blueprint, render_template, request, redirect, url_for, flash
from stack import to_value

MAX_NODES = 31          # most nodes the page allows
MAX_VALUE_LENGTH = 7    # longest value that fits inside a drawn node

# sizes used to draw the diagram (in pixels)
BOX_W = 80
BOX_H = 40
X_GAP = 96
Y_GAP = 90
PAD = 24

#                                               BINARY TREE IMPLEMENTATION


class Node:
    """A node in a binary tree."""
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


class BinaryTree:
    """A binary tree data structure."""
    def __init__(self, root_value=None):
        self.root = Node(root_value) if root_value is not None else None

    def insert_left(self, current_node, value):
        """Insert a node as the left child of the current node."""
        if current_node.left is None:
            current_node.left = Node(value)
        else:
            new_node = Node(value)
            new_node.left = current_node.left
            current_node.left = new_node

    def insert_right(self, current_node, value):
        """Insert a node as the right child of the current node."""
        if current_node.right is None:
            current_node.right = Node(value)
        else:
            new_node = Node(value)
            new_node.right = current_node.right
            current_node.right = new_node

    def preorder_traversal(self, start, traversal):
        """Traverse the tree in preorder (root, left, right)."""
        if start:
            traversal += (str(start.value) + " ")
            traversal = self.preorder_traversal(start.left, traversal)
            traversal = self.preorder_traversal(start.right, traversal)
        return traversal

    def inorder_traversal(self, start, traversal):
        """Traverse the tree in inorder (left, root, right)."""
        if start:
            traversal = self.inorder_traversal(start.left, traversal)
            traversal += (str(start.value) + " ")
            traversal = self.inorder_traversal(start.right, traversal)
        return traversal

    def postorder_traversal(self, start, traversal):
        """Traverse the tree in postorder (left, right, root)."""
        if start:
            traversal = self.postorder_traversal(start.left, traversal)
            traversal = self.postorder_traversal(start.right, traversal)
            traversal += (str(start.value) + " ")
        return traversal

    def search(self, root, key):
        """Search for a node with the given key in the binary tree."""
        if not root:
            return False
        if root.value == key:
            return True
        return self.search(root.left, key) or self.search(root.right, key)

    def find_node(self, key):
        """Return the first node (level by level) holding key, or None."""
        if self.root is None:
            return None
        queue = [self.root]
        while queue:
            node = queue.pop(0)
            if node.value == key:
                return node
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        return None

    def size(self):
        return self._count(self.root)

    def _count(self, node):
        return 0 if node is None else 1 + self._count(node.left) + self._count(node.right)

    def height(self):
        """Number of levels (an empty tree has 0, a single node has 1)."""
        return self._height(self.root)

    def _height(self, node):
        return 0 if node is None else 1 + max(self._height(node.left), self._height(node.right))

    def delete_node(self, root, key):
        """Delete the node holding key and return the root.
        This tree is not ordered, so the deepest, right-most node takes the deleted
        node's place and is then removed from the bottom. The tree stays connected."""
        if root is None:
            return None
        if root.left is None and root.right is None:
            return None if root.value == key else root

        queue = [root]
        key_node = None
        last = None
        last_parent = None
        while queue:
            node = queue.pop(0)
            if key_node is None and node.value == key:
                key_node = node
            for child in (node.left, node.right):
                if child:
                    last, last_parent = child, node
                    queue.append(child)

        if key_node is None:
            return root

        key_node.value = last.value
        if last_parent.right is last:
            last_parent.right = None
        else:
            last_parent.left = None
        return root

    def delete(self, key):
        """Delete key from the tree. Returns True if it was found."""
        if self.find_node(key) is None:
            return False
        self.root = self.delete_node(self.root, key)
        return True

    def clear(self):
        self.root = None

    def layout(self, found=None):
        """Work out where to draw each node. Returns None for an empty tree, otherwise a
        dict with the nodes, the lines between them and the size of the drawing."""
        if self.root is None:
            return None

        nodes = []
        edges = []
        column = [0]      # next free column; handing them out left to right gives the in-order position
        deepest = [0]

        def place(node, depth):
            if node is None:
                return None
            left = place(node.left, depth + 1)
            x = PAD + BOX_W // 2 + column[0] * X_GAP
            column[0] += 1
            y = PAD + BOX_H // 2 + depth * Y_GAP
            deepest[0] = max(deepest[0], depth)
            right = place(node.right, depth + 1)

            entry = {'value': node.value, 'x': x, 'y': y,
                     'rx': x - BOX_W // 2, 'ry': y - BOX_H // 2,
                     'root': depth == 0,
                     'found': found is not None and str(node.value) == found}
            nodes.append(entry)
            for child in (left, right):
                if child is not None:
                    edges.append({'x1': x, 'y1': y + BOX_H // 2,
                                  'x2': child['x'], 'y2': child['y'] - BOX_H // 2})
            return entry

        place(self.root, 0)
        return {'nodes': nodes, 'edges': edges,
                'width': PAD * 2 + BOX_W + (column[0] - 1) * X_GAP,
                'height': PAD * 2 + BOX_H + deepest[0] * Y_GAP,
                'box_w': BOX_W, 'box_h': BOX_H}


#                                               BINARY TREE ROUTES (blueprint)

binarytree_bp = Blueprint('binarytree', __name__)   # app.py registers this
bt = BinaryTree()                                   # one shared binary tree, kept in memory while the server runs

ORDERS = {
    'preorder':   ('Preorder',    BinaryTree.preorder_traversal),
    'inorder':    ('Inorder',     BinaryTree.inorder_traversal),
    'postorder':  ('Postorder',   BinaryTree.postorder_traversal),
}


def back():
    return redirect(url_for('binarytree.binarytree'))


def read_value(text, empty_message="Type a value first."):
    """Return (value, error). error is None when the input is fine."""
    text = text.strip()
    if text == "":
        return None, empty_message
    if len(text) > MAX_VALUE_LENGTH:
        return None, f"That is too long. Use {MAX_VALUE_LENGTH} characters or fewer."
    value = to_value(text)
    if isinstance(value, float) and not math.isfinite(value):
        value = text                      # 'nan' and 'inf' stay as text
    return value, None


def insert_child(side):
    value, error = read_value(request.form.get('value', ''))
    parent_value, parent_error = read_value(request.form.get('parent', ''), "Type the parent value.")

    if error:
        flash(error, "error")
    elif parent_error:
        flash(parent_error, "error")
    elif bt.root is None:
        flash("The tree is empty. Set a root first.", "error")
    elif bt.size() >= MAX_NODES:
        flash(f"The tree is full ({MAX_NODES} nodes).", "error")
    elif bt.find_node(value) is not None:
        flash(f'"{value}" is already in the tree.', "error")
    else:
        parent = bt.find_node(parent_value)
        if parent is None:
            flash(f'"{parent_value}" is not in the tree.', "error")
        else:
            if side == 'left':
                bt.insert_left(parent, value)
            else:
                bt.insert_right(parent, value)
            flash(f'Inserted "{value}" as the {side} child of "{parent_value}".', "success")
    return back()


@binarytree_bp.route('/binarytree')
def binarytree():
    found = request.args.get('found')
    return render_template('binarytree.html',
                           tree=bt.layout(found),
                           size=bt.size(),
                           levels=bt.height(),
                           root_value=bt.root.value if bt.root else None)

@binarytree_bp.route('/binarytree/root', methods=['POST'])
def bt_set_root():
    value, error = read_value(request.form.get('value', ''))
    if error:
        flash(error, "error")
    elif bt.root is not None:
        flash("The tree already has a root. Clear the tree to start over.", "error")
    else:
        bt.root = Node(value)
        flash(f'Root set to "{value}".', "success")
    return back()

@binarytree_bp.route('/binarytree/insert_left', methods=['POST'])
def bt_insert_left():
    return insert_child('left')

@binarytree_bp.route('/binarytree/insert_right', methods=['POST'])
def bt_insert_right():
    return insert_child('right')

@binarytree_bp.route('/binarytree/search', methods=['POST'])
def bt_search():
    value, error = read_value(request.form.get('value', ''))
    if error:
        flash(error, "error")
    elif bt.root is None:
        flash("The tree is empty.", "error")
    elif bt.search(bt.root, value):
        flash(f'Found "{value}"!', "success")
        return redirect(url_for('binarytree.binarytree', found=value))
    else:
        flash(f'"{value}" is not in the tree.', "error")
    return back()

@binarytree_bp.route('/binarytree/delete', methods=['POST'])
def bt_delete():
    value, error = read_value(request.form.get('value', ''))
    if error:
        flash(error, "error")
    elif bt.root is None:
        flash("The tree is empty.", "error")
    elif not bt.delete(value):
        flash(f'"{value}" is not in the tree.', "error")
    else:
        flash(f'Deleted "{value}".', "success")
    return back()

@binarytree_bp.route('/binarytree/traverse', methods=['POST'])
def bt_traverse():
    order = request.form.get('order', '')
    if order not in ORDERS:
        flash("Pick a traversal.", "error")
    elif bt.root is None:
        flash("The tree is empty.", "error")
    else:
        name, method = ORDERS[order]
        flash(f"{name}: {method(bt, bt.root, '').strip()}", "success")
    return back()

@binarytree_bp.route('/binarytree/sample', methods=['POST'])
def bt_sample():
    bt.clear()
    bt.root = Node("R")
    bt.insert_left(bt.root, "A")
    bt.insert_right(bt.root, "B")
    bt.insert_left(bt.root.left, "C")
    bt.insert_right(bt.root.left, "D")
    bt.insert_left(bt.root.right, "E")
    bt.insert_right(bt.root.right, "F")
    bt.insert_left(bt.root.right.right, "G")
    flash("Sample tree loaded.", "success")
    return back()

@binarytree_bp.route('/binarytree/clear', methods=['POST'])
def bt_clear():
    bt.clear()
    flash("Tree cleared.", "success")
    return back()


# Example usage. This block does not run when app.py imports the file.
if __name__ == "__main__":

    tree = BinaryTree("R")

    tree.insert_left(tree.root, "A")
    tree.insert_right(tree.root, "B")
    tree.insert_left(tree.root.left, "C")
    tree.insert_right(tree.root.left, "D")
    tree.insert_left(tree.root.right, "E")
    tree.insert_right(tree.root.right, "F")
    tree.insert_left(tree.root.right.right, "G")

    print()
    print("Preorder traversal:   " + tree.preorder_traversal(tree.root, ""))
    print("Inorder traversal:    " + tree.inorder_traversal(tree.root, ""))
    print("Postorder traversal:  " + tree.postorder_traversal(tree.root, ""))
    print()