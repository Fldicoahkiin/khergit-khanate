def inside(x, y, P):
    c = False; n = len(P); j = n-1
    for i in range(n):
        if (P[i][1] > y) != (P[j][1] > y) and x < (P[j][0]-P[i][0])*(y-P[i][1])/(P[j][1]-P[i][1])+P[i][0]: c = not c
        j = i
    return c
