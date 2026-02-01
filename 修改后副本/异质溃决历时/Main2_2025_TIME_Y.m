%%  清空环境变量
% warning off;             % 关闭报警信息
% close all;               % 关闭开启的图窗
% clear;                   % 清空变量
% clc;                     % 清空命令行
global input1 input2 input3 input4;
%%  添加路径
addpath("RF_Toolbox\") 
% setenv('MinGW_HOME','C:\MATLAB2020A\mingw64')
% configuremingw('C:\MATLAB2020A\mingw64')
addpath('lightgbm_toolbox\');
loadlibrary('lib_lightgbm.dll', 'c_api.h');
input1 = input1 * 0.8;
% 基学习器矩阵计算
% input1=96; input2=1400; input3=790; input4=5.51;
Main_SVM_BWO3_T(input1, input2, input3, input4);
Main_RF_BWO3_T(input1, input2, input3, input4);
Main_BP_BWO3_T(input1, input2, input3, input4);

% 预测数据归类
[assigned_cluster] = classify_T(input1, input2, input3, input4);
cluster = assigned_cluster;

if cluster == 1
    baseModelFiles = {'T-2ensemble_BWO_SVR_model_1.mat', ...
                      'T-2ensemble_BWO_RF_model_1.mat', ...
                      'T-2ensemble_BWO_BP_model_1.mat'};
    load '20250319TT_GAUSSIAN_test_data1_1.mat';
    res_test = res2;
elseif cluster == 2
    baseModelFiles = {'T-2ensemble_BWO_SVR_model_2.mat', ...
                  'T-2ensemble_BWO_RF_model_2.mat', ...
                  'T-2ensemble_BWO_BP_model_2.mat'};
    load '20250319TT_GAUSSIAN_test_data2_2.mat';
    res_test = res4;
else
    baseModelFiles = {'T-2ensemble_BWO_SVR_model_3.mat', ...
              'T-2ensemble_BWO_RF_model_3.mat', ...
              'T-2ensemble_BWO_BP_model_3.mat'};
    load '20250319TT_GAUSSIAN_test_data3_3.mat';
    res_test = res6;
end
nModels = numel(baseModelFiles);
%% 获取特征及目标
% 循环加载每个基模型的预测结果
for i = 1:nModels
    data = load(baseModelFiles{i}); % 加载MAT文件
    disp(baseModelFiles{i});
    % 初始化一个空矩阵用于存储结果
    Predicted_value_test = [];
    Observed_value_test = [];
    Predicted_value_test_all = [];
    Observed_value_test_all = [];
    matrix = [];
    matrix1 = [];
%     Predicted_value_test = reshape(data.test_stacking_P', [], 1);

    % 假设 matrix 是一个矩阵
    matrix = data.test_stacking_P; % 示例数据
    
    % 初始化一个空向量，用于存储结果
    Predicted_value_test = matrix(:, 1); % 从第一列开始
    
    % 将其他列依次追加到结果向量的末尾
    for j = 2:size(matrix, 2)
        Predicted_value_test = [Predicted_value_test; matrix(:, j)];
    end

    % 假设 matrix 是一个矩阵
    matrix1 = data.test_stacking_V; % 示例数据
    
    % 初始化一个空向量，用于存储结果
    Observed_value_test = matrix1(:, 1); % 从第一列开始
    
    % 将其他列依次追加到结果向量的末尾
    for k = 2:size(matrix1, 2)
        Observed_value_test = [Observed_value_test; matrix1(:, k)];
    end

    if cluster == 1
        Predicted_value_test_all = mean(data.test_stacking_all, 2); % 数据数量
    elseif cluster == 2
        Predicted_value_test_all = mean(data.test_stacking_all2, 2); % 数据数量
    elseif cluster == 3
        Predicted_value_test_all = mean(data.test_stacking_all3, 2); % 数据数量
    else
        Predicted_value_test_all = mean(data.test_stacking_all4, 2); % 数据数量
    end

    Observed_value_test_all = res_test(:, end);

    trainMetaFeatures(:, i) = Predicted_value_test; % 提取训练集预测结果
    testMetaFeatures(:, i) = Observed_value_test; % 提取测试集预测结果
    testallMetaFeatures(:, i) = Predicted_value_test_all; % 提取原始测试集预测结果
    testallresMetaFeatures(:, i) = Observed_value_test_all; % 提取原始测试集预测结果 
end

trainMetaFeatures_t = trainMetaFeatures';
testMetaFeatures_t = mean(testMetaFeatures, 2)';

trainMetaFeatures_tt = testallMetaFeatures';
testMetaFeatures_tt = mean(testallresMetaFeatures, 2)';

%% 数据归一化
[p_train, ps_input] = mapminmax(trainMetaFeatures_t, 0, 1);
p_test = mapminmax('apply', trainMetaFeatures_tt, ps_input);

[t_train, ps_output] = mapminmax(testMetaFeatures_t, 0, 1);
t_test = mapminmax('apply', testMetaFeatures_tt, ps_output);

p_train = p_train'; p_test = p_test';
t_train = t_train'; t_test = t_test';

metaModel = fitlm(p_train, t_train);

%%  仿真测试
% 线性回归
finalPredictions0 = predict(metaModel, p_train);  
finalPredictions = predict(metaModel, p_test);  

%%  数据转置
finalPredictions0 = finalPredictions0'; 
finalPredictions = finalPredictions';

%% 数据反归一化
FinalPredictions0 = mapminmax('reverse', finalPredictions0, ps_output);
FinalPredictions = mapminmax('reverse', finalPredictions, ps_output);

% 计算准确率
%  R2
R1 = 1 - norm(testMetaFeatures_t  - FinalPredictions0)^2 / norm(testMetaFeatures_t - mean(testMetaFeatures_t))^2;
R2 = 1 - norm(testMetaFeatures_tt  - FinalPredictions)^2 / norm(testMetaFeatures_tt - mean(testMetaFeatures_tt))^2;
% size(FinalPredictions)
% 计算 MAE (Mean Absolute Error)
MAE1 = mean(abs(testMetaFeatures_t  - FinalPredictions0));
MAE2 = mean(abs(testMetaFeatures_tt - FinalPredictions));
% 计算 RMSE (Root Mean Square Error)
RMSE1 = sqrt(mean((testMetaFeatures_t  - FinalPredictions0).^2));
RMSE2 = sqrt(mean((testMetaFeatures_tt - FinalPredictions).^2));
% 计算 RSR
RSR1 = RMSE1 / std(testMetaFeatures_t);      % 训练集RSR
RSR2 = RMSE2 / std(testMetaFeatures_tt);     % 测试集RSR
% 计算MAPE (Mean Absolute Percentage Error)
MAPE1 = mean(abs((testMetaFeatures_t - FinalPredictions0) ./ testMetaFeatures_t));  % 训练集MAPE
MAPE2 = mean(abs((testMetaFeatures_tt - FinalPredictions) ./ testMetaFeatures_tt)); % 测试集MAPE

M = size(testMetaFeatures_t, 2);
N = size(testMetaFeatures_tt, 2);

if cluster == 1
    load('T-2BWO_SVR_result_1_5.mat');
    apredictedFinal = predictedFinal(cluster,:);

    load('T-2BWO_RF_result_1_5.mat');
    bpredictedFinal = predictedFinal(cluster,:);

    load('T-2BWO_BP_result_1_5.mat');
    cpredictedFinal = predictedFinal(cluster,:);
elseif cluster == 2
    load('T-2BWO_SVR_result_2_5.mat');
    apredictedFinal = predictedFinal(cluster,:);

    load('T-2BWO_RF_result_2_5.mat');
    bpredictedFinal = predictedFinal(cluster,:);

    load('T-2BWO_BP_result_2_5.mat');
    cpredictedFinal = predictedFinal(cluster,:);
else
    load('T-2BWO_SVR_result_3_5.mat');
    apredictedFinal = predictedFinal(cluster,:);

    load('T-2BWO_RF_result_3_5.mat');
    bpredictedFinal = predictedFinal(cluster,:);

    load('T-2BWO_BP_result_3_5.mat');
    cpredictedFinal = predictedFinal(cluster,:);
end


%% 加入判断其是哪个聚类的流程

newDataNorm1 = apredictedFinal';

newDataNorm2 = [bpredictedFinal(1,1); bpredictedFinal(1,2); bpredictedFinal(1,3); bpredictedFinal(1,4); bpredictedFinal(1,5)];

newDataNorm3 = [cpredictedFinal(1,1); cpredictedFinal(1,2); cpredictedFinal(1,5); cpredictedFinal(1,4); cpredictedFinal(1,5)];

newDataNorm = [newDataNorm1 newDataNorm2 newDataNorm3]';

% [NewDataNorm, ps_input] = mapminmax(newDataNorm, 0, 1);
NewDataNorm = newDataNorm';

% 使用训练好的元模型进行预测
predictedNorm = predict(metaModel, NewDataNorm);

% % 反归一化，得到最终预测结果
predictedFinal = predictedNorm;%mapminmax('reverse', predictedNorm, ps_output);
FinalpredictedFinal = mean(predictedFinal);
% 输出预测结果
% disp('预测结果为：');
% disp(FinalpredictedFinal);


