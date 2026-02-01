function Main_LightGBM_BWO3_T(input1, input2, input3, input4)
%%  加载工具箱
addpath('lightgbm_toolbox\')
loadlibrary('lib_lightgbm.dll', 'c_api.h')
%% 导入数据
load 20250319TT_GAUSSIAN_train_data1.mat
load 20250319TT_GAUSSIAN_test_data1_1.mat

load 20250319TT_GAUSSIAN_train_data2.mat
load 20250319TT_GAUSSIAN_test_data2_2.mat

load 20250319TT_GAUSSIAN_train_data3.mat
load 20250319TT_GAUSSIAN_test_data3_3.mat

SOM_R2_train_all = zeros(3, 1);
SOM_R2_test_all = zeros(3, 1);
SOM_mae_train_all = zeros(3, 1);
SOM_mae_test_all = zeros(3, 1);
SOM_mbe_train_all = zeros(3, 1);
SOM_mbe_test_all = zeros(3, 1);
SOM_mape_train_all = zeros(3, 1);
SOM_mape_test_all = zeros(3, 1);
SOM_rmse_train_all = zeros(3, 1);
SOM_rmse_test_all = zeros(3, 1);
SOM_rsr_train_all = zeros(3, 1);
SOM_rsr_test_all = zeros(3, 1);

SOM_R2_test_all_all = zeros(3, 1);
SOM_mae_test_all_all = zeros(3, 1);
SOM_mbe_test_all_all = zeros(3, 1);
SOM_mape_test_all_all = zeros(3, 1);
SOM_rmse_test_all_all = zeros(3, 1);
SOM_rsr_test_all_all = zeros(3, 1);

for i = 1:3
    if i == 1
        res_train = res1;
    elseif i == 2
        res_train = res3;
    else 
        res_train = res5;
    end

    if i == 1
        res_test = res2;
    elseif i == 2
        res_test = res4;
    else
        res_test = res6;
    end   
    %% 数据分析
    num_folds = 5;                              % 交叉验证折数
    outdim = 1;                                  % 最后一列为输出
    % 原始训练集
    num_samples = size(res_train, 1);                  % 样本个数
    % res = res_train(randperm(num_samples), :);         % 打乱数据集（不希望打乱时，注释该行）
    f_ = size(res_train, 2) - outdim;                  % 输入特征维度
    
    % 原始测试集
    num_samples1 = size(res_test, 1);                  % 样本个数
    % res = res_test(randperm(num_samples), :);         % 打乱数据集（不希望打乱时，注释该行）
    f_1 = size(res_test, 2) - outdim;                  % 输入特征维度
    P_test_all = res_test(:, 1:f_1)';
    T_test_all = res_test(:, f_1 + 1:end)';
    Z = size(P_test_all, 2);

    %% 超参数优化（移到 K 折交叉验证外部）
    % 在整个训练集上进行一次超参数优化
    P_train_all = res_train(:, 1:f_)';
    T_train_all = res_train(:, f_ + 1:end)';
    
    % 数据归一化
    [p_train_all, ps_input] = mapminmax(P_train_all, 0, 1);
    [t_train_all, ps_output] = mapminmax(T_train_all, 0, 1);
    p_train_all = p_train_all'; 
    t_train_all = t_train_all';

    if i == 1
        Hyperparameter_filename = 'T-BWO_LightGBM_Hyperparameter_1.mat';
    elseif i == 2
        Hyperparameter_filename = 'T-BWO_LightGBM_Hyperparameter_2.mat';
    else
        Hyperparameter_filename = 'T-BWO_LightGBM_Hyperparameter_3.mat';
    end
    % 加载文件中的变量
    load(Hyperparameter_filename);

    %% 初始化交叉验证
    cv = cvpartition(num_samples, 'KFold', num_folds);
    
    R2_train_all = zeros(num_folds, 1);
    R2_test_all = zeros(num_folds, 1);
    R2_test_all_all = zeros(num_folds, 1);
    mae_train_all = zeros(num_folds, 1);
    mae_test_all = zeros(num_folds, 1);
    mae_test_all_all = zeros(num_folds, 1);
    mbe_train_all = zeros(num_folds, 1);
    mbe_test_all = zeros(num_folds, 1);
    mbe_test_all_all = zeros(num_folds, 1);
    mape_train_all = zeros(num_folds, 1);
    mape_test_all = zeros(num_folds, 1);
    mape_test_all_all = zeros(num_folds, 1);
    rmse_train_all = zeros(num_folds, 1);
    rmse_test_all = zeros(num_folds, 1);
    rmse_test_all_all = zeros(num_folds, 1);
    rsr_train_all = zeros(num_folds, 1);
    rsr_test_all = zeros(num_folds, 1);
    rsr_test_all_all = zeros(num_folds, 1);
    %% K折验证
    for k = 1:num_folds
        %%  划分训练集和测试集
        train_idx = cv.training(k);
        test_idx = cv.test(k);
        
        P_train = res_train(train_idx, 1:f_)';
        T_train = res_train(train_idx, f_ + 1:end)';
        M = size(P_train, 2);
    
        P_test = res_train(test_idx, 1:f_)';
        T_test = res_train(test_idx, f_ + 1:end)';
        N = size(P_test, 2);
    
        %%  数据归一化
        [p_train, ps_input] = mapminmax(P_train, 0, 1);
        p_test = mapminmax('apply', P_test, ps_input);
        
        [t_train, ps_output] = mapminmax(T_train, 0, 1);
        t_test = mapminmax('apply', T_test, ps_output);
        
    %     [p_test_all, ps_input_all] = mapminmax(P_test_all, 0, 1);
    %     [t_test_all, ps_output_all] = mapminmax(T_test_all, 0, 1);
        p_test_all = mapminmax('apply', P_test_all, ps_input);
        t_test_all = mapminmax('apply', T_test_all, ps_output);
        %%  矩阵转置
        p_train = p_train'; p_test = p_test';
        t_train = t_train'; t_test = t_test';
        t_test_all = t_test_all';p_test_all = p_test_all';
        
        %%  加载数据到 GBM
        pv_train = lgbmDataset(p_train);
        setField(pv_train, 'label', t_train);
        
        pv_test = lgbmDataset(p_test, pv_train);
        setField(pv_test, 'label', t_test);
   
        %%  设置参数
        parameters = containers.Map;
        parameters('verbose') = 1;                                              % 可视化训练信息
        parameters('task') = 'train';                                           % 训练模型
        parameters('num_threads') = 1;                                          % 阈值
        parameters('num_leaves') = best_num_leaves;                             % 叶子节点数 
        parameters('max_depth') = best_max_depth;                               % 树的深度
        parameters('bagging_freq') = 3;                                         % 建树的样本采样比例  
        parameters('metric') = 'rmse';                                          % 评价指标
        parameters('learning_rate') = best_learning_rate;                       % 学习率
        parameters('boosting_type') = 'gbdt';                                   % 设置提升类型
        parameters('feature_fraction') = best_feature_fraction;                                     % 建树的特征选择比例
        parameters('bagging_fraction') = 0.8;                                     % 建树的样本采样比例
        parameters('objective') = 'regression';                                 % 回归任务
        parameters('lambda_l2') = 1;                  % 新增，L2正则化
        
        %%  训练网络
        num_boost_round = best_num_boost_round;                   % 最大迭代次数
        early_stopping_rounds = 50;             % 早停参数
        [booster, bestIteration, metrics, metricNames] = train(pv_train, parameters, num_boost_round, pv_test, early_stopping_rounds);
              
        %%  特征的重要性
        importance = booster.importance('split', bestIteration);
        
        %%  仿真测试
        t_sim1 = booster.predictMatrix(p_train, bestIteration);
        t_sim2 = booster.predictMatrix(p_test , bestIteration);
        t_sim3 = booster.predictMatrix(p_test_all , bestIteration);
        %%  数据转置
        t_sim1 = t_sim1'; t_sim2 = t_sim2';t_sim3 = t_sim3';
        
        %%  数据反归一化
        T_sim1 = mapminmax('reverse', t_sim1, ps_output);
        T_sim2 = mapminmax('reverse', t_sim2, ps_output);
        T_sim3 = mapminmax('reverse', t_sim3, ps_output);
    
        % 峰值流量
        if i == 1
            train_stacking_P(:,k) = T_sim1';
            train_stacking_V(:,k) = T_train';
            test_stacking_P(:,k) = T_sim2';
            test_stacking_V(:,k) = T_test';
        
            test_stacking_all(:,k) = T_sim3';
        elseif i == 2
            train_stacking_P2(:,k) = T_sim1';
            train_stacking_V2(:,k) = T_train';
            test_stacking_P2(:,k) = T_sim2';
            test_stacking_V2(:,k) = T_test';
        
            test_stacking_all2(:,k) = T_sim3';
        elseif i == 3
            train_stacking_P3(:,k) = T_sim1';
            train_stacking_V3(:,k) = T_train';
            test_stacking_P3(:,k) = T_sim2';
            test_stacking_V3(:,k) = T_test';
        
            test_stacking_all3(:,k) = T_sim3';
        else
            train_stacking_P4(:,k) = T_sim1';
            train_stacking_V4(:,k) = T_train';
            test_stacking_P4(:,k) = T_sim2';
            test_stacking_V4(:,k) = T_test';
        
            test_stacking_all4(:,k) = T_sim3';  %% 注意 注意 注意 有多少个训练集就要多少个记录单元               
        end
         
        %% 相关指标计算
        % RMSE
        error1 = sqrt(sum((T_sim1 - T_train).^2) ./ M);
        error2 = sqrt(sum((T_sim2 - T_test).^2) ./ N);
        error3 = sqrt(sum((T_sim3 - T_test_all).^2) ./ Z);
    
        rmse_train_all(k) = error1;
        rmse_test_all(k) = error2;
        rmse_test_all_all(k) = error3;
    
        % R2   
        R1 = 1-sum((T_train-T_sim1).^2)/sum((T_train-mean(T_train)).^2);%1-norm(T_train-T_sim1')^2/norm(T_train-mean(T_train))^2;
        R2 = 1-sum((T_test-T_sim2).^2)/sum((T_test-mean(T_test)).^2);%1-norm(T_test-T_sim2')^2/norm(T_test-mean(T_test))^2;
        R3 = 1-sum((T_test_all-T_sim3).^2)/sum((T_test_all-mean(T_test_all)).^2);%1-norm(T_test-T_sim2')^2/norm(T_test-mean(T_test))^2;
    
        R2_train_all(k) = R1;
        R2_test_all(k) = R2;
        R2_test_all_all(k) = R3; 
    
        %  MAPE
        mape1 = sum(abs((T_sim1 - T_train)./T_train)) ./ M ;
        mape2 = sum(abs((T_sim2 - T_test )./T_test )) ./ N ;
        mape3 = sum(abs((T_sim3 - T_test_all )./T_test_all )) ./ Z ;
    
        mape_train_all(k) = mape1;
        mape_test_all(k) = mape2;
        mape_test_all_all(k) = mape3;
    
        % MAE
        mae1 = sum(abs(T_sim1 - T_train)) ./ M ;
        mae2 = sum(abs(T_sim2 - T_test )) ./ N ;
        mae3 = sum(abs(T_sim3 - T_test_all )) ./ Z ;
    
        mae_train_all(k) = mae1;
        mae_test_all(k) = mae2;
        mae_test_all_all(k) = mae3;
          
        % MBE
        mbe1 = sum(T_sim1 - T_train) ./ M ;
        mbe2 = sum(T_sim2 - T_test ) ./ N ;
        mbe3 = sum(T_sim3 - T_test_all ) ./ Z ;
    
        mbe_train_all(k) = mbe1;
        mbe_test_all(k) = mbe2;
        mbe_test_all_all(k) = mbe3;


        % RSR (Relative Squared Root Error)
        rsr1 = error1 / std(T_train);
        rsr2 = error2 / std(T_test);
        rsr3 = error3 / std(T_test_all);

        rsr_train_all(k) = rsr1;
        rsr_test_all(k) = rsr2;
        rsr_test_all_all(k) = rsr3;
    
        % 新输入数据
         pnewData = [input1, input2, input3, input4]; % 溃决历时

        % 对新输入数据进行归一化处理
        [NewDataNorm,ps_input] = mapminmax(pnewData,0,1);
        
        t_sim11 = booster.predictMatrix(NewDataNorm, bestIteration);
        % 反归一化，得到最终预测结果
        predictedFinal(i,k) = mapminmax('reverse', t_sim11, ps_output);

        result_filename = sprintf('T-2BWO_LightGBM_result_%d_%d.mat', i, k);  % 生成每折的文件名
        save(result_filename,'predictedFinal');  % 保存训练好的模型
    end
end
