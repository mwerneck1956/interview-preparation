from typing import Optional

class ListNode:
    next: Optional[ListNode]
    val: int
    
    def __init__(self, val, next : Optional[ListNode] = None) -> None:
        self.val = val
        self.next = next
        
    
    
class LinkedList:
    root :  Optional[ListNode]
    
    def __init__(self, root: Optional[ListNode] = None) -> None:
        self.root = root
    
    def insert(self, val: int):
        if not self.root:
            self.root = ListNode(val)
        else:
            current = self.root
            while(current.next):
                current = current.next
            
            current.next = ListNode(val)
    
    def print(self):
        current = self.root
        
        while(current):
            print(f'{current.val} -> ')            
            current = current.next
    
    def remove(self):
        pass
        
    
    def reverse(self):
        pass
            
        
list = LinkedList(ListNode(10))
list.insert(20)
list.insert(30)

list.print()        
        