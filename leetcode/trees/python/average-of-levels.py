from typing import Optional,List
from collections import deque

class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


class Solution:
    def averageOfLevels(self, root: Optional[TreeNode]) -> List[float]: 
        if(root is None):
            return []       
 
        
        queue = deque([root])
        averages = []
        
    
        while(queue):
            level_size = len(queue)
            level_sum = 0
            
            for _ in range(level_size):
                node = queue.pop()
                
                level_sum += node.val
                
                if(node.left):
                    queue.appendleft(node.left)
                
                if(node.right):
                    queue.appendleft(node.right)
            
            averages.append(level_sum/level_size)
            
        return averages
            

                
root = TreeNode(3, TreeNode(9) , TreeNode(20, TreeNode(15) , TreeNode(7)))

solution = Solution()
print(solution.averageOfLevels(root))