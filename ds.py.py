import heapq
import math
from time import perf_counter
from pathlib import Path

class DeliveryGraph:
    def __init__(self):
        self.roads = {}
    def add_location(self, name):
        if not name.strip() or name in self.roads:
            raise ValueError('Empty or duplicate location')
        self.roads[name] = {}
    def add_road(self, a, b, distance):
        if a not in self.roads or b not in self.roads or a == b:
            raise ValueError('Invalid road endpoints')
        if not math.isfinite(distance) or distance <= 0:
            raise ValueError('Distance must be positive and finite')
        self.roads[a][b] = self.roads[b][a] = distance
    def shortest(self, start):
        if start not in self.roads:
            raise ValueError('Unknown location')
        dist = dict.fromkeys(self.roads, math.inf)
        prev = {}
        dist[start] = 0
        heap = [(0, start)]
        while heap:
            d, u = heapq.heappop(heap)
            if d != dist[u]:
                continue
            for v, w in self.roads[u].items():
                if d + w < dist[v]:
                    dist[v] = d + w
                    prev[v] = u
                    heapq.heappush(heap, (d+w, v))
        return dist, prev
    def path(self, start, end):
        if end not in self.roads:
            raise ValueError('Unknown destination')
        dist, prev = self.shortest(start)
        if math.isinf(dist[end]):
            return math.inf, []
        route = [end]
        while route[-1] != start:
            route.append(prev[route[-1]])
        return dist[end], route[::-1]
    def tour(self, start, stops, greedy=True):
        if start not in self.roads or any(s not in self.roads for s in stops):
            raise ValueError('Unknown location')
        pending = list(dict.fromkeys(s for s in stops if s != start))
        current = start
        order, route, total = [start], [start], 0
        while pending:
            dist, prev = self.shortest(current)
            nxt = min(pending, key=lambda s: (dist[s], s)) if greedy else pending[0]
            if math.isinf(dist[nxt]):
                raise ValueError('Unreachable deliveries: ' + ', '.join(pending))
            leg = [nxt]
            while leg[-1] != current:
                leg.append(prev[leg[-1]])
            route.extend(leg[::-1][1:])
            total += dist[nxt]
            order.append(nxt)
            pending.remove(nxt)
            current = nxt
        return order, route, total

def sample():
    g = DeliveryGraph()
    for name in ['Hub','A','B','C','D']:
        g.add_location(name)
    for a,b,w in [('Hub','A',4),('Hub','B',6),('A','B',3),('A','C',5),('B','D',2),('C','D',4),('A','D',8)]:
        g.add_road(a,b,w)
    return g

def schedule(g, start, stops, speed=30, service=5):
    if not math.isfinite(speed) or speed <= 0 or not math.isfinite(service) or service < 0:
        raise ValueError('Invalid speed or service time')
    order, route, total = g.tour(start, stops)
    elapsed = 0
    rows = []
    for a,b in zip(order,order[1:]):
        d,_ = g.path(a,b)
        elapsed += 60*d/speed
        rows.append((b, round(elapsed,2), round(elapsed+service,2)))
        elapsed += service
    return rows

def benchmark():
    rows = []
    for n in (10,100,1000):
        g = DeliveryGraph()
        for i in range(n): g.add_location(str(i))
        for i in range(n-1): g.add_road(str(i),str(i+1),1)
        for i in range(n-5): g.add_road(str(i),str(i+5),3)
        t = perf_counter()
        for _ in range(20): g.shortest('0')
        shortest_ms = (perf_counter()-t)*1000/20
        stops = [str(i) for i in range(1,min(n,10))]
        t = perf_counter()
        for _ in range(5): g.tour('0',stops)
        rows.append((n, shortest_ms,(perf_counter()-t)*1000/5))
    return rows

def tests():
    g = sample()
    def rejects(fn):
        try: fn()
        except ValueError: return True
        return False
    checks = [('Shortest path',g.path('Hub','D')==(8,['Hub','B','D'])),('Greedy tour',g.tour('Hub',['C','D','B','A'])[2]==13),('Unknown location',rejects(lambda:g.path('X','A'))),('Negative road',rejects(lambda:g.add_road('A','B',-2))),('Duplicate location',rejects(lambda:g.add_location('A'))),('Same location',g.path('A','A')==(0,['A'])),('Empty stops',g.tour('Hub',[])[2]==0),('Invalid speed',rejects(lambda:schedule(g,'Hub',['A'],0)))]
    g.add_location('X')
    checks += [('Disconnected path',g.path('Hub','X')==(math.inf,[])),('Disconnected tour',rejects(lambda:g.tour('Hub',['X'])))]
    return checks

def visualize(g, route=None, filename='network.png'):
    import networkx as nx
    import matplotlib.pyplot as plt
    graph = nx.Graph()
    graph.add_nodes_from(g.roads)
    for a, neighbors in g.roads.items():
        for b,w in neighbors.items(): graph.add_edge(a,b,weight=w)
    pos = nx.spring_layout(graph,seed=42)
    plt.figure(figsize=(8,5))
    nx.draw_networkx(graph,pos,node_color='#b9d9f5',node_size=1100)
    nx.draw_networkx_edge_labels(graph,pos,edge_labels=nx.get_edge_attributes(graph,'weight'))
    if route: nx.draw_networkx_edges(graph,pos,edgelist=list(zip(route,route[1:])),edge_color='green',width=3)
    plt.title('Optimized route' if route else 'Delivery network')
    plt.axis('off'); plt.tight_layout(); plt.savefig(filename,dpi=150); plt.close()
    print('Saved:',filename)

def main():
    g = sample()
    while True:
        print('\nSMART DELIVERY ROUTE OPTIMIZATION SYSTEM\n1. Display network\n2. Add location\n3. Add road\n4. Shortest path\n5. Optimize route\n6. Schedule deliveries\n7. Compare routes\n8. Benchmark\n9. Visualize network\n10. Visualize route\n11. Run tests\n12. Exit')
        try:
            c = input('Choice: ').strip()
            if c=='1':
                for a,b in g.roads.items(): print(a,b)
            elif c=='2': g.add_location(input('Location: ').strip())
            elif c=='3': g.add_road(input('From: ').strip(),input('To: ').strip(),float(input('Distance km: ')))
            elif c=='4':
                d,p=g.path(input('Start: ').strip(),input('End: ').strip()); print('Distance:',d,'km | Path:', ' -> '.join(p)) if p else print('No path available')
            elif c in ('5','6','7','10'):
                start=input('Start: ').strip(); stops=input('Delivery stops (space separated): ').split()
                order,route,d=g.tour(start,stops)
                print('Delivery order:', ' -> '.join(order)); print('Road path:', ' -> '.join(route)); print('Distance:',d,'km')
                if c=='6':
                    print('Location | Arrival min | Departure min')
                    for row in schedule(g,start,stops,float(input('Speed km/h: ')),float(input('Service minutes: '))): print(*row)
                elif c=='7':
                    original=g.tour(start,stops,False)[2]; print('Original:',original,'km | Saved:',original-d,'km | Reduction:',round(100*(original-d)/original,2) if original else 0,'%')
                elif c=='10': visualize(g,route,'optimized.png')
            elif c=='8':
                print('Nodes | Dijkstra ms | Greedy ms')
                for n,a,b in benchmark(): print(n,round(a,4),round(b,4))
            elif c=='9': visualize(g)
            elif c=='11':
                for name,ok in tests(): print(name,':','PASS' if ok else 'FAIL')
            elif c=='12': break
            else: print('Invalid choice')
        except (ValueError,ImportError,OSError) as e: print('Error:',e)
        except (EOFError,KeyboardInterrupt): break

if __name__=='__main__': main()
