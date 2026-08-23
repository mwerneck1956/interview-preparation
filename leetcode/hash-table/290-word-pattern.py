import string


class Solution:
    def wordPattern(self, pattern: str, s: str) -> bool:
        words = s.split(' ')
        
        if(len(pattern) != len(words)):
            return False
        
        word_to_char = dict()
        char_to_word = dict()
        
        
        for index,word in enumerate(words):
            char = pattern[index]
            
            if not(word_to_char.get(word)):
                
                if(char_to_word.get(char)):
                    return False
                
                word_to_char[word] = char
                char_to_word[char] = word
            
            if(char != word_to_char[word]):
                return False
                

        return True


pattern = "abc"
s = "b c a"

solution = Solution()
print(solution.wordPattern(pattern, s))