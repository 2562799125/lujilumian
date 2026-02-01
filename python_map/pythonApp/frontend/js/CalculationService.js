
class CalculationService {
    constructor(apiBase) {
        this.apiBase = apiBase;
        this.selectedModel = null;
        this.selectedDamTypes = {
            'peak_flow': 'homo',
            'breach_time': 'homo'
        };
    }

    // Handle model selection
    selectModel(modelType) {
        this.selectedModel = modelType;
        
        // Update UI for model selection
        document.querySelectorAll('.model-option > div').forEach(div => {
            div.classList.remove('border-cyan-500');
            div.classList.add('border-blue-900');
        });
        
        // Try to find the element and update it
        // Note: The HTML structure relies on specific class/layout, we do a best-effort visual update
        const options = document.querySelectorAll('.model-option');
        options.forEach(opt => {
            if (opt.getAttribute('onclick') && opt.getAttribute('onclick').includes(`'${modelType}'`)) {
                const innerDiv = opt.querySelector('div');
                if (innerDiv) {
                    innerDiv.classList.remove('border-blue-900');
                    innerDiv.classList.add('border-cyan-500');
                }
            }
        });
    }

    // Handle dam type selection (homo/hetero)
    selectDamType(modelType, damType, btnElement) {
        this.selectedDamTypes[modelType] = damType;
        
        // Update button styles in the same group
        const parent = btnElement.parentElement;
        parent.querySelectorAll('.dam-type-btn').forEach(btn => {
            btn.classList.remove('border-cyan-500', 'text-white', 'bg-cyan-900', 'bg-opacity-50');
            btn.classList.add('border-gray-600', 'text-gray-400', 'hover:bg-gray-700');
        });
        
        btnElement.classList.remove('border-gray-600', 'text-gray-400', 'hover:bg-gray-700');
        btnElement.classList.add('border-cyan-500', 'text-white', 'bg-cyan-900', 'bg-opacity-50');
        
        // Also select the parent model
        this.selectModel(modelType);
    }

    // Fill form parameters from a map point
    fillForm(point) {
        if (!point || !point.details) return;
        
        const d = point.details;
        
        // Helper to set value if element exists
        const setVal = (id, val) => {
            const el = document.getElementById(id);
            if (el && val !== undefined && val !== null) el.value = val;
        };

        // Fill Page 3 (Risk) fields
        setVal('risk_height', d.height);
        setVal('risk_volume', d.volume); 
        setVal('risk_width', d.width); 
        
        // Fill Page 2 (Prediction) fields
        setVal('height', d.height);
        setVal('volume', d.volume);
        setVal('width', d.width);
        
        console.log('Form data filled from map point:', point.name);
    }

    // Main calculation function
    async calculate(pageId) {
        if (!this.selectedModel && pageId === 'page3') {
            throw new Error('请先选择一个预测目标');
        }
        
        if (!this.selectedModel && pageId === 'page2') {
             throw new Error('请先选择一个模型');
        }

        const params = this.collectParameters(pageId);
        
        // UI Loading State
        this.setLoading(pageId, true);

        try {
            const result = await this._callApi(this.selectedModel, params);
            return result;
        } catch (error) {
            console.error('Calculation failed:', error);
            throw error;
        } finally {
            this.setLoading(pageId, false);
        }
    }

    // Collect parameters from DOM based on page
    collectParameters(pageId) {
        const params = {};
        const prefix = pageId === 'page3' ? 'risk_' : '';
        
        // List of all possible parameter IDs (without prefix)
        const paramKeys = [
            'height', 'width', 'volume', 'material', 'Cd', 'MI', 'd90', 
            'bt_0', 'bt_end', 'bt_up', 'Z_end', 'Z_1', 'Db', 'L_1', 
            'step', 'duration', 'dt', 'fica', 'ficb', 'ficc', 'm', 
            'stage1', 'stage2', 'stage3', 'Volume', 'MaterialValue',
            'Hs', 'Hw0', 'QIN', 'Z0', 'Por0', 'B0', 'd30', 'D50', 
            'g', 'v', 'DamLength', 'Ps', 'pw', 'FAI', 'C', 'state'
        ];

        paramKeys.forEach(key => {
            const el = document.getElementById(prefix + key);
            if (el) {
                // Convert to float if it's a number, else keep string
                const val = parseFloat(el.value);
                params[key] = isNaN(val) ? el.value : val;
            }
        });
        
        // Special case for dam type in risk page
        if (pageId === 'page3' && this.selectedDamTypes[this.selectedModel]) {
            params['dam_type'] = this.selectedDamTypes[this.selectedModel];
        }
        
        return params;
    }

    async _callApi(model, params) {
        console.log(`Calling API for ${model} with params:`, params);
        
        let endpoint = `${this.apiBase}/models/calculate`;
        
        // Use specific endpoints for specific models if needed
        const specificEndpoints = ['breach', 'chen', 'dambrk', 'mpm', 'vanrijn'];
        if (specificEndpoints.includes(model.toLowerCase())) {
            endpoint = `${this.apiBase}/models/${model.toLowerCase()}`;
        }

        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                model: model,
                parameters: params
            })
        });

        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || '计算请求失败');
        }
        
        return data;
    }

    setLoading(pageId, isLoading) {
        if (pageId === 'page3') {
            const initial = document.getElementById('risk-initial-container');
            const loading = document.getElementById('risk-loading-container');
            const result = document.getElementById('risk-result-container');
            
            if (isLoading) {
                if(initial) initial.classList.add('hidden');
                if(result) result.classList.add('hidden');
                if(loading) loading.classList.remove('hidden');
            } else {
                if(loading) loading.classList.add('hidden');
                // Result showing is handled by updateUI
            }
        } else {
            const initial = document.getElementById('initial-container');
            const loading = document.getElementById('loading-container');
            const result = document.getElementById('result-container');
            
            if (isLoading) {
                if(initial) initial.classList.add('hidden');
                if(result) result.classList.add('hidden');
                if(loading) loading.classList.remove('hidden');
            } else {
                if(loading) loading.classList.add('hidden');
            }
        }
    }
}
