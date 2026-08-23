from typing import List

class Solution:
    def numBusesToDestination(self, routes: List[List[int]], source: int, target: int) -> int:
        bus_options_on_station = dict[int, list[int]]()
        
        station_bus = list()
        
        bus_options_on_station.update()
        
        for bus in range(len(routes)):
            bus_route_len = len(routes[bus])
            
            
            for bus_station in range(bus_route_len):
                print(f"Bus : {bus} to station {bus_station}")
                
            
            
    


routes = [[1,2,7],[3,6,7]]
source = 1 
target = 6

solution = Solution()
print(solution.numBusesToDestination(routes,source,target))

