from binary_tree import TreeNode, print_tree


class Solution:    
    def __init__(self):
        self.set : set[int] = set()
        
    def tree_to_sorted_list(self, root):
        elements = []    
        stack = []
        
        current = root
        
        while(current or stack):    
    
            while(current):
                stack.append(current)
                current = current.left
            
            current = stack.pop()
            elements.append(current.val)
            
            current = current.right
            
        return elements
    
    def merge(self, list_a : list , list_b: list):
        merged = []
        a_index = 0
        b_index = 0
        
        while(a_index < len(list_a) and b_index < len(list_b)):
            a_element = list_a[a_index]
            b_element = list_b[b_index]
            
            if(a_element < b_element):
                merged.append(a_element)
                a_index+=1
            else:
                merged.append(b_element)
                b_index += 1
                
        if(a_index < len(list_a)):
            merged.extend(list_a[a_index:])
            
        elif(b_index < len(list_b)):
            merged.extend(list_b[b_index:])
        
        return merged
                            
    
    def getAllElements(self, root1: Optional[TreeNode], root2: Optional[TreeNode]) -> List[int]:        
        list_a = self.tree_to_sorted_list(root1)
        list_b = self.tree_to_sorted_list(root2)
        
        
        return self.merge(list_a, list_b)

    
    
        
root1 = TreeNode(5, TreeNode(2, TreeNode(1, TreeNode(-1))), TreeNode(10))
root2 = TreeNode(4, TreeNode(6))

solution = Solution()
print(solution.getAllElements(root1,root2))