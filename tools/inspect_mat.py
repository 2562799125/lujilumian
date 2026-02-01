import scipy.io
import os

base_path = "修改后副本"

def load_mat(filename):
    path = os.path.join(base_path, filename)
    return scipy.io.loadmat(path)

try:
    data1 = load_mat("20250310_GAUSSIAN_train_data1.mat")
    print("Data1 keys:", [k for k in data1.keys() if not k.startswith('__')])
    
    data3 = load_mat("20250310_GAUSSIAN_train_data3.mat")
    print("Data3 keys:", [k for k in data3.keys() if not k.startswith('__')])
    
    data4 = load_mat("20250310_GAUSSIAN_train_data4.mat")
    print("Data4 keys:", [k for k in data4.keys() if not k.startswith('__')])

except Exception as e:
    print(e)
