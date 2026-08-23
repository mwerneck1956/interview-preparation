from typing import List

class Solution:
    def searchMatrix(self, matrix: List[List[int]], target: int) -> bool:
        left = 0
        right = len(matrix) * len(matrix[0]) - 1
        n = len(matrix[0])

        while left <= right:
            mid = (left + right) // 2

            midLine, midColumn = array_index_to_matrix(mid, n)

            if matrix[midLine][midColumn] == target:
                return True

            if target > matrix[midLine][midColumn]:
                left = mid + 1
            else:
                right = mid - 1

        return False


def array_index_to_matrix(index: int, n: int):
    line = index // n
    column = index % n

    return line, column