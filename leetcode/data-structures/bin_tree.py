from typing import Optional

class TreeNode:
    value : int
    left : Optional[TreeNode]
    right : Optional[TreeNode]
    
    
    def __init__(self,element,left,right):
        self.value = element
        self.left = left
        self.right = right
        
    

class BinTree:
    root : Optional[TreeNode]
    
    def __init__(self, root : Optional[TreeNode]) -> None:
        if root:
            self.root = root
        self.root = None
    
    def insert(self, value : int):
        if not self.root:
            self.root =  TreeNode(value, None, None)
        
        self._insert(self.root, value)
        
    def _insert(self, parent: TreeNode, value : int):
        if value > parent.value:
            if(not parent.right):
                parent.right = TreeNode(value, None, None)
            else:
                self._insert(parent.right, value)
        elif(value < parent.value):
            if(not parent.left):
                parent.left = TreeNode(value, None, None)
            else:
                self._insert(parent.left, value)
                
                
                
    def print(self):
        self._print(self.root)
            
    def _print(self, node : Optional[TreeNode]):
        if(node):
            print(node.value)
            self._print(node.left)
            self._print(node.right)
            
    def in_order_traversal(self):
        if(not self.root):
            return
        
        def traversal(node : Optional[TreeNode]):        
            if(not node):
                return 

            traversal(node.left)
            print(node.value)
            traversal(node.right)
        
        traversal(self.root)
    
                 
                
            
    
    
bin_tree = BinTree(None)

bin_tree.insert(10)

# Lado esquerdo
bin_tree.insert(5)
bin_tree.insert(3)
bin_tree.insert(2)
bin_tree.insert(1)
bin_tree.insert(4)
bin_tree.insert(7)
bin_tree.insert(6)

# Lado direito
bin_tree.insert(15)
bin_tree.insert(20)

bin_tree.in_order_traversal()