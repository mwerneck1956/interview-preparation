function floodFill(
    image: number[][],
    sr: number,
    sc: number,
    color: number
): number[][] {
    const originalColor = image[sr][sc]

    const stack: Array<{ line: number, column: number }> = [
        { line: sr, column: sc }
    ]

    while (stack.length) {
        const { line, column } = stack.pop()!

        if (image[line][column] === originalColor) {
            image[line][column] = color

            if (column < image[line].length - 1) {
                stack.push({ line, column: column + 1 })
            }

            if (column > 0) {
                stack.push({ line, column: column - 1 })
            }

            if (line > 0) {
                stack.push({ line: line - 1, column })
            }

            if (line < image.length - 1) {
                stack.push({ line: line + 1, column })
            }
        }
    }

    return image
}


const image = [[1, 1, 1], [1, 1, 0], [1, 0, 1]]
const sr = 1
const sc = 1
const color = 2


console.table(floodFill(image, sr, sc, color))