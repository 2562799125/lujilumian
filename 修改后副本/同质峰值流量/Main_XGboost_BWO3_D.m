function Main_XGboost_BWO3_D(input1, input2, input3, input4)
%% 导入数据
load 20250310_GAUSSIAN_train_data1.mat
load 20250310_GAUSSIAN_test_data1_1.mat
load 20250310_GAUSSIAN_train_data4.mat
load 20250310_GAUSSIAN_test_data4_4.mat
load 20250310_GAUSSIAN_train_data3.mat
load 20250310_GAUSSIAN_test_data3_3.mat

%% 初始化交叉验证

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
        res_train = res5;
    else 
        res_train = res7;
    end

    if i == 1
        res_test = res2;
    elseif i == 2
        res_test = res6;
    else
        res_test = res8;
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
    Z(1,i) = size(P_test_all, 2);

    P_train_all = res_train(:, 1:f_)';
    T_train_all = res_train(:, f_ + 1:end)';
    %% 超参数优化
    % 数据归一化
    [p_train_all, ps_input] = mapminmax(P_train_all, 0, 1);
    [t_train_all, ps_output] = mapminmax(T_train_all, 0, 1);
    p_train_all = p_train_all'; 
    t_train_all = t_train_all';
    
    if i == 1
        Hyperparameter_filename = 'BWO_XGBoost_Hyperparameter_1.mat';
    elseif i == 2
        Hyperparameter_filename = 'BWO_XGBoost_Hyperparameter_2.mat';
    else
        Hyperparameter_filename = 'BWO_XGBoost_Hyperparameter_3.mat';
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
        
        %%  数据转置 为适应模型的建立
        p_train = p_train'; p_test = p_test';
        t_train = t_train'; t_test = t_test';
        t_test_all = t_test_all';p_test_all = p_test_all';
        
        %%  建立模型
        xgbmodel = xgboost_train(p_train, t_train, params, num_trees);

        %%  预测
        t_sim1 = xgboost_test(p_train, xgbmodel);
        t_sim2 = xgboost_test(p_test , xgbmodel);
        t_sim3 = xgboost_test(p_test_all , xgbmodel);

        %%  数据反归一化
        T_sim1 = mapminmax('reverse', t_sim1', ps_output);
        T_sim2 = mapminmax('reverse', t_sim2', ps_output);
        T_sim3 = mapminmax('reverse', t_sim3', ps_output);
    
        % 峰值流量
        if i == 1
            train_stacking_P(:,k) = T_sim1';
            train_stacking_V(:,k) = T_train';
            test_stacking_P(:,k) = T_sim2';
            test_stacking_V(:,k) = T_test';
        
            test_stacking_all(:,k) = T_sim3';   %% 注意 注意 注意
        elseif i == 2
            train_stacking_P2(:,k) = T_sim1';
            train_stacking_V2(:,k) = T_train';
            test_stacking_P2(:,k) = T_sim2';
            test_stacking_V2(:,k) = T_test';
        
            test_stacking_all2(:,k) = T_sim3';  %% 注意 注意 注意
        elseif i == 3 
            train_stacking_P3(:,k) = T_sim1';
            train_stacking_V3(:,k) = T_train';
            test_stacking_P3(:,k) = T_sim2';
            test_stacking_V3(:,k) = T_test';
        
            test_stacking_all3(:,k) = T_sim3';  %% 注意 注意 注意
        else
            train_stacking_P4(:,k) = T_sim1';
            train_stacking_V4(:,k) = T_train';
            test_stacking_P4(:,k) = T_sim2';
            test_stacking_V4(:,k) = T_test';
        
            test_stacking_all4(:,k) = T_sim3';  %% 注意 注意 注意 有多少个训练集就要多少个记录单元   
        end
    
%         model_filename = sprintf('D-2BWO_XGBoost_model_%d_%d.mat', i, k);  % 生成每折的文件名
%         save(model_filename);  % 保存训练好的模型        
    
        %%  均方根误差 RMSE
        error1 = sqrt(sum((T_sim1 - T_train).^2)./M);
        error2 = sqrt(sum((T_test - T_sim2).^2)./N);
        error3 = sqrt(sum((T_test_all - T_sim3).^2)./Z(1,i));
    
        rmse_train_all(k) = error1;
        rmse_test_all(k) = error2;
        rmse_test_all_all(k) = error3;
        %% 决定系数
        R1 = 1 - norm(T_train - T_sim1)^2 / norm(T_train - mean(T_train))^2;
        R2 = 1 - norm(T_test -  T_sim2)^2 / norm(T_test -  mean(T_test ))^2;
        R3 = 1 - norm(T_test_all -  T_sim3)^2 / norm(T_test_all -  mean(T_test_all ))^2;
    
        R2_train_all(k) = R1;
        R2_test_all(k) = R2;
        R2_test_all_all(k) = R3;

        %% 平均绝对误差MAE
        mae1 = mean(abs(T_train - T_sim1));
        mae2 = mean(abs(T_test - T_sim2));
        mae3 = mean(abs(T_test_all - T_sim3));
    
        mae_train_all(k) = mae1;
        mae_test_all(k) = mae2;
        mae_test_all_all(k) = mae3;
    
        %% 平均绝对百分比误差MAPE
        mape1 = mean(abs((T_train - T_sim1)./T_train));
        mape2 = mean(abs((T_test - T_sim2)./T_test));
        mape3 = mean(abs((T_test_all - T_sim3)./T_test_all));
    
        mape_train_all(k) = mape1;
        mape_test_all(k) = mape2;
        mape_test_all_all(k) = mape3;
    
        % MBE
        mbe1 = sum(T_sim1 - T_train) ./ M ;
        mbe2 = sum(T_sim2 - T_test ) ./ N ;
        mbe3 = sum(T_sim3 - T_test_all ) ./ Z(1,i) ;
    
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
        
        t_sim11 = xgboost_test(NewDataNorm, xgbmodel);
        % 反归一化，得到最终预测结果
        predictedFinal(i,k) = mapminmax('reverse', t_sim11, ps_output);

        result_filename = sprintf('D-2BWO_XGBoost_result_%d_%d.mat', i, k);  % 生成每折的文件名
        save(result_filename,'predictedFinal');  % 保存训练好的模型
    end
end

