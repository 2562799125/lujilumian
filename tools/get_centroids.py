import scipy.io
import numpy as np
import os

base_path = "修改后副本"

def load_mat(filename):
    path = os.path.join(base_path, filename)
    return scipy.io.loadmat(path)

try:
    # Cluster 1
    data1 = load_mat("20250310_GAUSSIAN_train_data1.mat")
    test1 = load_mat("20250310_GAUSSIAN_test_data1_1.mat")
    res1 = data1['res1']
    res2 = test1['res2'] # Assuming res2 is in test1
    X1 = np.vstack((res1, res2))
    X1 = np.delete(X1, 4, axis=1)
    C1 = np.mean(X1, axis=0)
    
    # Cluster 2
    data3 = load_mat("20250310_GAUSSIAN_train_data3.mat")
    test3 = load_mat("20250310_GAUSSIAN_test_data3_3.mat")
    res5 = data3['res5']
    res6 = test3['res6'] # Assuming res6 is in test3
    X2 = np.vstack((res5, res6))
    X2 = np.delete(X2, 4, axis=1)
    C2 = np.mean(X2, axis=0)
    
    # Cluster 3
    data4 = load_mat("20250310_GAUSSIAN_train_data4.mat")
    test4 = load_mat("20250310_GAUSSIAN_test_data4_4.mat")
    res7 = data4['res7']
    res8 = test4['res8'] # Assuming res8 is in test4
    X3 = np.vstack((res7, res8))
    X3 = np.delete(X3, 4, axis=1)
    C3 = np.mean(X3, axis=0)
    
    print("Centroids:")
    print("C1:", C1.tolist())
    print("C2:", C2.tolist())
    print("C3:", C3.tolist())

except Exception as e:
    print(f"Error: {e}")
    # Print keys to debug if needed
    try:
        print("test1 keys:", [k for k in test1.keys() if not k.startswith('__')])
    except: pass
