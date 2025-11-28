x=eval(input("头"))
y=eval(input("腿"))
for i in range(1,x+1):
    j=x-i
    if 2*i+4*j ==y:
        print("鸡{}兔{}".format(i,j))
