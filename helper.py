from statistics import mean,median
import json
import matplotlib.pyplot as plt
import numpy as np

import matplotlib.pyplot as plt

fig, ax = plt.subplots()
fig.canvas.draw()

types = ['uncorrelated','strongly_correlated']
configurations = ['p','n','c','pnc']
sizes = [50,100,200,500]
ids = list(range(20))

runtimes = []
keys = []
positions = {50:'50',2:'100',200:'200',500:'500'}
#color = [0:'',1:,2:,3:]
plottype = {'uncorrelated':'x','strongly_correlated':'*'}
maximum = 0
total = 0
counter = 0
for size in sizes:
    mean_rt = 0
    for instance_type in types:
        for configuration in configurations:
            mean_runtime = 0
            cfs_found = 0
            for instance_id in ids:
                total +=1
                path = "results\\"+str(instance_id)+"_"+str(instance_type)+"_"+str(size)+"_1000_relative_" +str(configuration)+"_0.05.json"
                with open(path, 'r') as file:
                    data = json.load(file)
                    if data["total_runtime_in_s"] > maximum: maximum = data["total_runtime_in_s"]
                    mean_runtime += data["total_runtime_in_s"]
                    if data['result']:
                        cfs_found += 1
            print(size,configuration,cfs_found,round(mean_runtime*100)/100)
            mean_runtime = mean_runtime/20
            plt.plot([str(counter)],[mean_runtime],plottype[instance_type])
        mean_rt += mean_runtime
    mean_rt = (mean_rt/(len(types)*len(configurations)))/size*100
    runtimes.append(mean_rt)
    keys.append(str(counter))
    counter += 1

print("total",total,'max',maximum)

plt.plot(keys,runtimes,'ro')
#plt.xticks = keys
ax.set_xticklabels(sizes)

# Labels and Title
plt.xlabel('Relative CF Runtimes for Knapsack Instances')
plt.ylabel('Average runtime in seconds')

# Show plot
plt.tight_layout()
plt.show()


if False:
    # Data for runtimes
    size_50 = [28.57,17.02,63.52,17.53,0.01,17.51,125.17,0.01,118.90,104.49,156.58,158.85,140.67,183.69,150.75,152.99,109.82,145.77,211.72,168.63]
    size_100 = [61.18,601.92,556.18,655.63,363.03,493.34,474.58,412.32,368.59,440.11,535.65,604.84,556.09,491.39,336.04,587.47,376.06,774.60,518.15,327.50]
    size_200 = [232.13,229.52,215.32,232.41,191.96,224.16,219.44,177.72,203.87,169.44,194.25,203.53,196.54,204.46,175.27,205.11,174.55,190.85,191.98,167.43]
    size_50_korrelated = [171.37,0.03,0.01,0.01,143.06,0.01,0.02,643.58,0.01,190.51,194.19,175.74,144.55,0.02,119.57,155.58,206.87,0.01,169.26,0.01]

    print(mean(size_50),mean(size_100),mean(size_200),mean(size_50_korrelated))
    print(median(size_50),median(size_100),median(size_200),median(size_50_korrelated))

    # Example data
    array1 = np.array(size_50)
    array2 = np.array(size_100)
    array3 = np.array(size_200)
    array4 = np.array(size_50_korrelated)
    # Combine data into a list
    data = [array1, array2, array3,array4]

    # Plotting box plots
    plt.boxplot(data, labels=['50', '100', '200','50 (correlated)'])

    # Labels and Title
    plt.xlabel('Knapsack Instances by Size and Type')
    plt.ylabel('Runtime in seconds')
    plt.title('Comparison of Runtimes for Knapsack Instances')

    # Show plot
    plt.tight_layout()
    plt.show()


    candidate_vals = [504, 500, 496, 488, 484, 480, 472, 468, 464, 456, 452, 448, 440, 436, 432, 424, 420, 416, 408, 404, 400, 396, 392, 388, 384, 376, 372, 368, 360, 356, 352, 344, 340, 336, 328, 324, 320, 312, 308, 304, 296, 292, 288, 280, 276, 272, 268, 264, 260, 256, 248, 244, 240, 232, 228, 224, 216, 212, 208, 200, 196, 192, 184, 180, 176, 168, 164, 160, 152, 148, 144, 140, 136, 132, 128, 120, 116, 112, 104, 100, 96, 88, 84, 80, 72, 68, 64, 56, 52, 48, 40, 36, 32, 24, 20, 16, 12, 8, 4, 0]
    objectives = [125.0, 189.0, 61.0, 93.0, 157.0, 29.0, 109.0, 173.0, 45.0, 76.99999999999999, 141.0, 13.000000000000002, 116.99999999999999, 181.0, 53.0, 84.99999999999999, 149.0, 21.0, 100.99999999999999, 165.0, 37.0, 197.0, 69.0, 133.0, 5.0, 121.00000000000001, 185.0, 57.0, 89.0, 152.99999999999997, 25.0, 105.0, 169.0, 41.0, 73.0, 137.0, 9.0, 113.0, 177.0, 49.0, 81.0, 145.0, 16.999999999999996, 97.0, 161.0, 33.0, 193.0, 65.0, 129.0, 1.0, 122.99999999999999, 187.0, 59.0, 90.99999999999999, 155.0, 27.0, 106.99999999999999, 171.0, 43.0, 74.99999999999999, 139.0, 11.0, 115.0, 179.00000000000003, 51.0, 82.99999999999999, 147.0, 19.0, 98.99999999999999, 163.00000000000003, 35.0, 195.00000000000003, 66.99999999999999, 131.0, 3.0, 119.0, 183.0, 55.00000000000001, 87.0, 151.0, 22.999999999999996, 103.0, 167.0, 39.0, 71.0, 135.0, 7.0, 111.0, 175.0, 47.00000000000001, 79.0, 143.0, 15.0, 94.99999999999999, 159.0, 31.0, 191.0, 63.0, 127.0, 0.0]

    plt.plot(candidate_vals, objectives)

    # Labels and Title
    plt.xlabel('Objective Candidate Value')
    plt.ylabel('Cost of Counterfactucal')
    plt.title('Example of Structured Non-Convexities in CF Problem')

    # Show plot
    plt.tight_layout()
    plt.show()