from typing import List

class Solution:
    def floodFill(self, image: List[List[int]], sr: int, sc: int, color: int) -> List[List[int]]:
        original_color = image[sr][sc]

        if original_color == color:
            return image
        
        stack = [(sr,sc)]
        
        while(stack):
            line, column = stack.pop()
            
            if image[line][column] == original_color :
                image[line][column] = color
            
                ## left element
                if(column > 0):
                    stack.append((line, column - 1))
                
                ## right element
                if(column < len(image[line]) - 1):
                    stack.append((line, column + 1))
                    
                ## top element
                if(line > 0):
                    stack.append((line - 1, column))
                    
                if(line < len(image) - 1):
                    stack.append((line + 1, column))

        return image
                
                     

        
image = [[1,1,1],[1,1,0],[1,0,1]]
sr = 1
sc = 1
color = 2

solution = Solution()
print(solution.floodFill(image,sr,sc,color))



# [0,1,0]
# [0,2,0]
# [0,3,0]