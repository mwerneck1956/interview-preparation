from typing import List

class Solution:
    def maxAreaOfIsland(self, grid: List[List[int]]) -> int:
        rows = len(grid) 
        cols = len(grid[0])
      

        directions = [(0,1), (0,-1) , (1,0) , (-1,0)]
        stack = []

        max_area_of_island = 0

        for row in range(rows):       
                 
            for col in range(cols):
                if(grid[row][col] == 1):
                    island_area = 0
                    stack.append((row, col))
                    grid[row][col] = 0
                    
                    while(stack):
                        row,col = stack.pop()
                        island_area += 1
                     
                        
                        for new_row, new_col in directions:
                            adjacent_row = row + new_row
                            adjacent_col = col + new_col

                            if(adjacent_row >= 0 and adjacent_row < rows and adjacent_col >= 0 and adjacent_col < cols):
                                if(grid[adjacent_row][adjacent_col] == 1):
                                    grid[adjacent_row][adjacent_col] = 0
                                    stack.append((adjacent_row, adjacent_col))
          
                                
                    max_area_of_island = max(max_area_of_island, island_area)
                    
        return max_area_of_island
                    
    


grid = [[0,0,1,0,0,0,0,1,0,0,0,0,0],[0,0,0,0,0,0,0,1,1,1,0,0,0],[0,1,1,0,1,0,0,0,0,0,0,0,0],[0,1,0,0,1,1,0,0,1,0,1,0,0],[0,1,0,0,1,1,0,0,1,1,1,0,0],[0,0,0,0,0,0,0,0,0,0,1,0,0],[0,0,0,0,0,0,0,1,1,1,0,0,0],[0,0,0,0,0,0,0,1,1,0,0,0,0]]
                            
solution = Solution()
print(solution.maxAreaOfIsland(grid))