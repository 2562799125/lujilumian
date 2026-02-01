function [PRQ] = Main_program_Q(h, w, v, m, type)
    global input1 input2 input3 input4;
    % 特征输入（input1为坝高；input2为坝宽；input3为库容；input4为物质组成）
    Characteristics = '峰值流量'; % 根据不同预测任务更换关键词（峰值流量/溃决历时）
    
    if nargin >= 4
        input1 = h;
        input2 = w;
        input3 = v;
        input4 = m;
    else
        input1 = xlsread('Input_parameters.xlsx',1,'B1'); 
        input2 = xlsread('Input_parameters.xlsx',1,'B2'); 
        input3 = xlsread('Input_parameters.xlsx',1,'B3'); 
        [~, txt, ~] = xlsread('Input_parameters.xlsx', 1, 'B4');
        input4_text = txt{1, 1};
        
        failuretime_map = containers.Map({'土质为主', '土含块石', '块石夹土', '块石为主'}, {4.67, 5.51, 6.62, 10.26});
        discharge_map = containers.Map({'土质为主', '土含块石', '块石夹土', '块石为主'}, {16894.78, 8211.76, 3017.18, 3157.55});
        if strcmp(Characteristics, '溃决历时')
            param_map = failuretime_map;     
        else
            param_map = discharge_map;         
        end
        
        if isKey(param_map, input4_text)
            input4 = param_map(input4_text);
        else
            error('未知的物质组成类型: %s', input4_text);
        end
    end
    
    % valid_chars = ['峰值流量', '溃决历时'];
    if strcmp(Characteristics, '溃决历时')
        Class = "T";
    else
        Class = "D";
    end
    
    if Class == "D"
        if nargin == 5 && strcmp(type, 'homo')
            cluster = 1; % Force Homogeneous (D1)
        elseif nargin == 5 && strcmp(type, 'hetero')
            cluster = 3; % Force Heterogeneous (D3)
        else
            cluster = classify_D(input1, input2, input3, input4);
        end
    else
        cluster = classify_T(input1, input2, input3, input4);
    end
    
    file_map = struct(...
        'D1', struct('name', 'Main2_2025_D.m', 'folder', '同质峰值流量'), ...
        'D2', struct('name', 'Main2_2025_D.m', 'folder', '同质峰值流量'), ...
        'D3', struct('name', 'Main2_2025_D_Y.m', 'folder', '异质峰值流量'), ...
        'T1', struct('name', 'Main2_2025_TIME_Y.m', 'folder', '异质溃决历时'), ...
        'T2', struct('name', 'Main2_2025_TIME.m', 'folder', '同质溃决历时'), ...
        'T3', struct('name', 'Main2_2025_TIME_Y.m', 'folder', '异质溃决历时') ...
    );
    
    key = sprintf('%s%d', Class, cluster);
    if isfield(file_map, key)
        file_info = file_map.(key);
        base_path = fileparts(mfilename('fullpath'));
        file_path = fullfile(base_path, file_info.folder, file_info.name);
    
        run(file_path);
    else
        error('Class (%s) 或 cluster (%d) 有误。', Class, cluster);
    end
    PRQ = FinalpredictedFinal;
    disp('预测结果为：');
    disp(FinalpredictedFinal);
end