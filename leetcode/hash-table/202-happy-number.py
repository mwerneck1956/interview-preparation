class Solution:
    def isHappy(self, n: int) -> bool:
        digits = str(n)
        visited = set()
        
        while(True):
            sum = 0
            
            for digit in digits:
                sum += int(digit) * int(digit)
            
            if(sum == 1):
                return True
            
            if(sum in visited):
                return False
            
            visited.add(sum)
            digits = str(sum)
        
                
            
            
        



n = 19

solution = Solution()
print(solution.isHappy(n))
