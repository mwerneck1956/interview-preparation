from typing import List, Optional

class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
        
class Solution:
    def rightSideView(self, root: Optional[TreeNode]) -> List[int]:
        if(not root):
            return []
        
        right_side_view_nodes = [root.val]
        
        stack = [(root,0)]


        while(stack):
            node,level = stack.pop()
            
            if(level == len(right_side_view_nodes)):
                right_side_view_nodes.append(node.val)
            
            if(node.left):
                stack.append((node.left, level + 1))
            
            if(node.right):
                stack.append((node.right, level + 1))
                
        
        return right_side_view_nodes
            
solution = Solution()

tree = TreeNode(3 , TreeNode(1, TreeNode(2)) , TreeNode(5,None, TreeNode(10)))

print(solution.rightSideView(tree))