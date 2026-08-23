/**
 Do not return anything, modify board in-place instead.
 */
function solve(board: string[][]): void {
    const rows = board.length
    const cols = board[0].length

    for (let i = 0; i < rows; i++) {
        for (let j = 0; j < cols; j++) {
            if (isOnBorder({ row: i, col: j, rows, cols }) && board[i][j] === 'O') {
                board[i][j] = 'N'
                addAdjacentPositions({ row: i, col: j, rows, cols, board })
            }
        }
    }

    for (let i = 0; i < rows; i++) {
        for (let j = 0; j < cols; j++) {
            if(board[i][j] === 'O')
                board[i][j] = 'X'
            else if(board[i][j] === 'N')
                board[i][j] = 'O'
        }
    }

};


type AddAdjacentPositionsProps = {
    row: number
    col: number
    cols: number,
    rows: number,
    board: string[][]
}


function addAdjacentPositions({ row, col, cols, rows, board }: AddAdjacentPositionsProps) {
    const directions = [[0, 1], [0, -1], [1, 0], [-1, 0]]

    const stack: Array<{ row: number, col: number }> = [{ row, col }]

    for (const { row: neighborRow, col: neighBorColumn } of stack) {
        for (const [line, column] of directions) {
            const adjacent_row = neighborRow + line
            const adjacent_column = neighBorColumn + column

            if ((adjacent_row >= 0 && adjacent_row <= rows - 1) && (adjacent_column >= 0 && adjacent_column <= cols - 1)) {
                if (board[adjacent_row][adjacent_column] === 'O') {
                    board[adjacent_row][adjacent_column] = 'N'
                    stack.push({ row: adjacent_row, col: adjacent_column })
                }
            }
        }
    }
}

type IsOnBorderProps = {
    row: number
    col: number
    cols: number,
    rows: number
}

function isOnBorder({ row, col, rows, cols }: IsOnBorderProps) {
    return (row === 0 || row == rows - 1) || (col == 0 || col === cols - 1)
}


const board = [["X", "X", "X", "X"], ["X", "O", "O", "X"], ["X", "X", "O", "X"], ["X", "O", "X", "X"]]

console.log(solve(board))