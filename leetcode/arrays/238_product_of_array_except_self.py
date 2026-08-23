from typing import List

class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
        prefix = 1
        answer = [1]
        
        index = 0
        
        while(index < len(nums) - 1):
            answer.append(nums[index] * prefix)
            prefix = answer[index + 1]
            index+= 1
            
        suffix = 1        
        index = len(answer) - 2
        
        print(answer)
        
        while(index >= 0):
            suffix = suffix * nums[index + 1]
            answer[index] = answer[index] * suffix
            index-=1
            
        return answer
            

        
nums = [1,2,3,4]

solution = Solution()

print(solution.productExceptSelf(nums))