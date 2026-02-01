function fitness = getObjValue(parameter)

    %%  从主函数中获取训练数据
    pv_train = evalin('base', 'pv_train');
    pv_test = evalin('base', 'pv_test');
    p_train = evalin('base', 'p_train');
    t_train = evalin('base', 't_train');

    %% 获取最佳参数
    best_num_leaves = round(parameter(1));
    best_learning_rate = parameter(2);
    best_max_depth = round(parameter(3));

    %%  设置参数
    parameters = containers.Map;
    parameters('verbose') = 1;                                              % 可视化训练信息
    parameters('task') = 'train';                                           % 训练模型
    parameters('num_threads') = 1;                                          % 阈值
    parameters('num_leaves') = best_num_leaves;                             % 叶子节点数 
    parameters('max_depth') = best_max_depth;                               % 树的深度
    parameters('bagging_freq') = 7;                                         % 建树的样本采样比例  
    parameters('metric') = 'rmse';                                          % 评价指标
    parameters('learning_rate') = best_learning_rate;                       % 学习率
    parameters('boosting_type') = 'gbdt';                                   % 设置提升类型
    parameters('feature_fraction') = 0.9;                                   % 建树的特征选择比例
    parameters('bagging_fraction') = 0.9;                                   % 建树的样本采样比例
    parameters('objective') = 'regression';                                 % 回归任务

    %%  训练网络
    num_boost_round = 200;                   % 最大迭代次数
    early_stopping_rounds = 100;             % 早停参数
    [booster, bestIteration, ~, ~] = train(pv_train, parameters, num_boost_round, pv_test, early_stopping_rounds);

    %%  仿真测试
    t_sim1 = booster.predictMatrix(p_train, bestIteration);

    %%  数据转置
    t_sim1 = t_sim1'; 

    %% 计算误差
    fitness = sqrt(sum((t_sim1' - t_train).^2) ./ length(t_sim1));
    
    % %%  均方根误差为优化的目标函数值
    % if size(fitness, 1) == 0
    %     objValue = 100;
    % else
    %     objValue = fitness(1);
    % end

end