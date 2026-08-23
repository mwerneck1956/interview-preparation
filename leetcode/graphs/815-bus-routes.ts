function numBusesToDestination(routes: number[][], source: number, target: number): number {
    const busOptionsOnStations: Array<Set<number>> = []

    for (const bus in routes) {

        for (const busStop of routes[bus]) {
            if (!busOptionsOnStations[busStop]) {
                busOptionsOnStations[busStop] = new Set()
            }
            busOptionsOnStations[busStop].add(bus)
        }
    }

    const startingOptions = busOptionsOnStations[source]

    if (!startingOptions) return -1

    const visitedBuses = new Set()

    //bus,depth
    const queue: Array<[number, number]> = []

    for (const bus of startingOptions) {
        queue.push([bus, 1])
    }



    while (queue.length > 0) {
        const [bus, busQuantity] = queue.shift()!

        const busItinerary = routes[bus]

      
        if (busItinerary.includes(target)) {
            return busQuantity
        }


        for (const busStop of busItinerary) {
            const nextBuses = busOptionsOnStations[busStop]

            if (!nextBuses) continue

            for (const nextBus of nextBuses) {
                if (!visitedBuses.has(nextBus)) {
                    visitedBuses.add(nextBus)
                    queue.push([nextBus, busQuantity + 1])
                }
            }
        }
    }

    return -1



};

const routes = [[1, 2, 7], [3, 6, 7]]
const source = 1
const target = 6

console.log(numBusesToDestination(routes, source, target))