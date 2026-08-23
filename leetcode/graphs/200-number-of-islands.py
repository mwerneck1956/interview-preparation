from typing import List

class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        number_of_islands = 0
        marker = 'X'

        stack = []

        for line in range(len(grid)):
            for column in range(len(grid[line])):
                if grid[line][column] == "1":
                    number_of_islands += 1
                    stack.append((line, column))
                    
                    while(stack):
                        current_line,current_column = stack.pop()
                        grid[current_line][current_column] = marker
                        
                        #top
                        if(current_line > 0 and grid[current_line - 1][current_column] == '1'):
                            stack.append((current_line - 1, current_column))
                        
                        #bottom
                        if(current_line < len(grid) - 1 and grid[current_line + 1][current_column] == '1'):
                            stack.append((current_line + 1, current_column))
                            
                        #left
                        if(current_column > 0 and grid[current_line][current_column - 1] == '1'):
                            stack.append((current_line, current_column - 1))
                        
                        #right
                        if(current_column < len(grid[current_line]) - 1 and grid[current_line][current_column + 1] == '1'):
                            stack.append((current_line, current_column + 1))
        
        return number_of_islands
                            
                        
            
    
        
solution = Solution()

grid = [
  ["1","1","0","0","0"],
  ["1","1","0","0","0"],
  ["0","0","1","0","0"],
  ["0","0","0","1","1"]
]

print(solution.numIslands(grid))

