from typing import List

class Solution:
    def numEnclaves(self, grid: List[List[int]]) -> int:
        stack = []
        rows = len(grid)
        cols = len(grid[0])
        
        enclaves = 0

        for row in range(rows):
            for col in range(cols):
                if(grid[row][col] == 1):
                    enclaves += 1
                    
                    if(self.is_on_border(row,col,rows,cols)):
                        stack.append((row,col))
                        grid[row][col] = 0
            
                    
        #right, left, top, bottom
        directions = [(0,1) , (0, -1) , (1, 0), (-1, 0)]      
        
        
        while(stack):
            row, column = stack.pop()
            enclaves -= 1
       
            
            
            for new_row, new_column in directions:
                adjacent_row = new_row + row
                adjacent_column = new_column + column
                
                if(adjacent_row >= 0 and adjacent_row < rows and adjacent_column >= 0 and adjacent_column < cols):
                    if(grid[adjacent_row][adjacent_column] == 1):
                        grid[adjacent_row][adjacent_column] = 0
                        stack.append((adjacent_row, adjacent_column))
        
        
        return enclaves
                 
    
    def is_on_border(self,row, col, rows, cols):
        return row == 0 or row == rows - 1 or col == 0 or col == cols - 1
    
    
    
solution = Solution()

grid = [[0,0,0,0],[1,0,1,0],[0,1,1,0],[0,0,0,0]]

print(solution.numEnclaves(grid))