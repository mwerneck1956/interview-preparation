from typing import List


letters_map = {
    "2" : 'abc',
    "3" : 'def',
    "4" : 'ghi',
    "5" : 'jkl',
    "6": 'mno',
    "7": 'pqrs',
    "8": 'tuv',
    "9" : 'wxyz'
}

class Solution:
    def letterCombinations(self, digits: str) -> List[str]:
        combinations = [""]
        
        for digit in digits:
            group_letters = letters_map[digit]
            new_combinations = []

            for letter in group_letters:
                for combination in combinations:
                    new_combinations.append(combination + letter)
            
            combinations = new_combinations
                
        
        return combinations
        
        
        


digits = '2'

solution = Solution()
print(solution.letterCombinations(digits))

## abc def
# ad ae af bd be bf cd ce cf

