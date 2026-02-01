function [assigned_cluster] = classify_T(input1, input2, input3, input4)
load 20250319TT_GAUSSIAN_train_data1.mat
load 20250319TT_GAUSSIAN_train_data2.mat
load 20250319TT_GAUSSIAN_train_data3.mat
load 20250319TT_GAUSSIAN_test_data1_1.mat
load 20250319TT_GAUSSIAN_test_data2_2.mat
load 20250319TT_GAUSSIAN_test_data3_3.mat

X1 = [res1; res2]; % 簇1
X1(:, 5) = [];     
X2 = [res3; res4]; % 簇2
X2(:, 5) = [];     
X3 = [res5; res6]; % 簇3
X3(:, 5) = [];  

K = 3;
C = zeros(K, size(X1, 2));  % 初始化质心矩阵（3x5）
% 计算每个簇的质心
C(1, :) = mean(X1, 1);  % 簇1（Q1）的质心
C(2, :) = mean(X2, 1);  % 簇2（Q2）的质心
C(3, :) = mean(X3, 1);  % 簇3（Q3）的质心
new_data = [input1, input2, input3, input4];
% 计算new_data到每个质心的欧几里得距离
dist = pdist2(new_data, C, 'euclidean'); 

% 分配到最近簇
[~, assigned_cluster] = min(dist, [], 2);

% 显示结果
disp('新数据分配的簇:');
disp(assigned_cluster);