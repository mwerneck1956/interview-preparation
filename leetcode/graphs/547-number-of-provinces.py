from typing import List

# Fazer versao iterativa


class Solution:
    def findCircleNum(self, isConnected: List[List[int]]) -> int:
        n = len(isConnected)    
        visited = set()
        provinces = 0

        def dfs(city):
            visited.add(city)

            for neighbor in range(n):
                if isConnected[city][neighbor] and neighbor not in visited:
                    dfs(neighbor)
                    
        for city in range(n):
            if(city not in visited):
                provinces += 1
                dfs(city)
        
        return provinces


isConnected = [[1,1,0],[0,1,0],[0,0,1]]

solution = Solution()
print(solution.findCircleNum(isConnected))