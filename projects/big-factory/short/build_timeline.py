"""short: timeline.json from durs.json + lines.json (captions) + sfx cues. GAP/LEAD/TAIL = 0.6/0.4/1.0"""
import json, os
B = os.path.dirname(os.path.abspath(__file__))
durs = json.load(open(f'{B}/durs.json')); lines = json.load(open(f'{B}/lines.json', encoding='utf-8'))
GAP, LEAD, TAIL = 0.6, 0.4, 1.0
starts, t = [], LEAD
for d in durs:
    starts.append(round(t, 3)); t += d + GAP
end = round(t - GAP + TAIL, 3)
CUES = [(0,1.0,'slam'),(0,1.4,'pop'),(0,1.8,'pop'),(1,.1,'whoosh'),(1,1.0,'slam'),(2,.3,'pop'),(2,.9,'pop'),
 (3,.4,'pop'),(3,2.4,'stamp'),(3,4.2,'whoosh'),(3,6.2,'pop'),(4,.3,'pop'),(4,1.3,'pop'),
 (5,.7,'clunk'),(5,1.7,'clunk'),(5,2.4,'pop'),(6,.2,'splash'),(6,.6,'splash'),(6,3.0,'pop'),(6,4.0,'poof'),(6,5.0,'twang'),(6,5.5,'pop'),
 (7,.5,'pop'),(7,1.8,'poof'),(7,3.4,'pop'),(7,4.5,'poof'),(7,4.7,'pop'),
 (8,.8,'twang'),(8,1.5,'thud'),(8,1.9,'poof'),(8,3.2,'poof'),(8,3.6,'slam'),
 (9,.4,'pop'),(9,1.5,'slam'),(9,3.3,'whoosh'),(9,4.2,'pop'),
 (10,.3,'whoosh'),(10,1.6,'twang'),(10,3.0,'twang'),(11,.4,'pop'),(11,2.0,'whoosh'),(11,3.4,'slam'),
 (12,.3,'pop'),(12,.9,'whoosh'),(13,.3,'pop'),(13,1.8,'thud'),(13,2.5,'poof'),(13,3.4,'pop'),(13,4.8,'poof'),
 (14,.3,'slam'),(14,1.4,'whoosh'),(15,.5,'pop'),(15,1.4,'whoosh'),
 (16,.4,'whoosh'),(16,1.8,'slam'),(16,3.2,'slam'),(17,.4,'thud'),(17,1.4,'whoosh'),
 (18,.9,'whoosh'),(19,1.2,'slam'),(19,2.2,'pop'),(20,.3,'pop'),(20,1.0,'pop'),
 (21,.4,'whoosh'),(21,2.3,'stamp'),(21,3.4,'poof'),(21,4.2,'thud'),(21,5.0,'thud'),
 (22,.4,'clunk'),(22,.8,'pop'),(23,.5,'whoosh'),(23,2.0,'pop'),(23,3.2,'slam'),(24,.3,'whoosh')]
sfx = [[k, round(starts[b] - .1 + o, 3)] for b, o, k in CUES]
hoof = [[starts[10] + .3, starts[10] + 5.2], [starts[11] + .3, starts[11] + 4.0], [starts[15] + .3, starts[15] + 3.4]]
caps = [{'t': starts[i], 'd': durs[i], 'txt': lines[i][0]} for i in range(len(durs))]
json.dump({'times': {'end': end}, 'starts': starts, 'durs': durs, 'sfx': sfx, 'hoof': hoof, 'caps': caps}, open(f'{B}/timeline.json', 'w'), indent=1)
print('end', end, 'beats', len(starts), 'lines', len(lines))
