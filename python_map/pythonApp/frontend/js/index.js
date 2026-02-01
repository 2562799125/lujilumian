// Global variables
const API_BASE = '/api'; // Use relative path for production compatibility
let currentPage = 'page1';
let floodChart = null;
let modelChart = null;
let resultChartInstance = null;
let currentModelData = null;
let caseData = [];
let allLocations = [];
let selectedModel = null;
let selectedDamTypes = {
    'peak_flow': 'homo',
    'breach_time': 'homo'
};
let precomputedData = {};
let map = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', async function() {
    console.log('DOM Content Loaded');
    
    // Initialize Services
    try {
        if (typeof CalculationService === 'undefined' || typeof MapInteraction === 'undefined') {
            throw new Error('Required modules (CalculationService or MapInteraction) are not loaded.');
        }
        calculationService = new CalculationService(API_BASE);
        mapManager = new MapInteraction('amap-container', API_BASE);
        
        // Set up Map Selection Callback
        mapManager.setSelectionCallback((point) => {
            calculationService.fillForm(point);
            showDamDetails(point);
        });
        
        // Set up Map Deselect Callback
        mapManager.setMapClickCallback(() => {
            closeDamDetails();
        });
        
        // Setup UI Synchronization between pages
        setupDataSynchronization();
    } catch (e) {
        console.error('Service Initialization Failed:', e);
        alert('系统组件加载失败: ' + e.message);
    }
    
    // Load precomputed data
    await loadPrecomputedData();
    
    // Show default page
    showPage('page1');
    
    // Initialize charts
    initializeCharts();
    
    // Add chart settings listeners
    setupChartListeners();
    
    // Initialize AMap and Data
    setTimeout(async () => {
        // Use MapInteraction Manager instead of manual initialization
        if (mapManager && mapManager.init()) {
            await loadCaseData();
            await mapManager.loadRiskData(); 
        } else {
            console.error('MapManager initialization failed');
            // Fallback (though ideally shouldn't happen if dependencies are met)
            initAMap();
            await loadCaseData();
            await loadRiskMapData();
        }
        
        // Setup fullscreen button
        const fsBtn = document.getElementById('fullscreen-btn');
        if (fsBtn) {
            fsBtn.onclick = toggleFullscreen;
        }
    }, 1000);
});

// Page Navigation
function showPage(pageId) {
    document.querySelectorAll('.page-content').forEach(page => {
        page.classList.add('hidden');
    });
    
    const targetPage = document.getElementById(pageId);
    if (targetPage) {
        targetPage.classList.remove('hidden');
    }
    currentPage = pageId;
    
    document.querySelectorAll('.bottom-nav a').forEach(link => {
        link.classList.remove('nav-active');
    });
    
    const activeLink = document.querySelector(`.bottom-nav a[onclick="showPage('${pageId}')"]`);
    if (activeLink) {
        activeLink.classList.add('nav-active');
    }

    selectedModel = null;
    document.querySelectorAll('.model-option > div').forEach(div => {
        div.classList.remove('border-cyan-500');
        div.classList.add('border-blue-900');
    });
}

// Model Selection
window.selectModel = function(modelType) {
    if (calculationService) {
        calculationService.selectModel(modelType);
    } else {
        console.error('CalculationService not initialized');
    }
}

// Dam Type Selection
window.selectDamType = function(modelType, damType, btnElement) {
    if (calculationService) {
        calculationService.selectDamType(modelType, damType, btnElement);
    }
}

// Calculate Model
window.calculateModel = async function() {
    if (!calculationService) {
        console.error('CalculationService not initialized');
        return;
    }
    
    try {
        const data = await calculationService.calculate(currentPage);
        
        // Update UI with results
        if (currentPage === 'page3') {
            updateRiskUI(data);
        } else if (currentPage === 'page2') {
            updatePredictionUI(data);
        }
    } catch (e) {
        alert(e.message);
    }
}

// UI Update Helpers
function updateRiskUI(data) {
    const resultContainer = document.getElementById('risk-result-container');
    if (resultContainer) resultContainer.classList.remove('hidden');
    
    const modelEl = document.getElementById('risk-result-model');
    if (modelEl) modelEl.textContent = data.model || '-';
    
    const valEl = document.getElementById('risk-result-value');
    if (valEl) valEl.textContent = formatNumber(data.result);
    
    const styleEl = document.getElementById('risk-result-style');
    if (styleEl) styleEl.textContent = data.curve_style || '-';
    
    // Render Chart
    const ctx = document.getElementById('riskChart');
    if (ctx) {
        renderChart(ctx, data, '风险评估结果');
    }
}

function updatePredictionUI(data) {
    const resultContainer = document.getElementById('result-container');
    if (resultContainer) resultContainer.classList.remove('hidden');
    
    const modelEl = document.getElementById('result-model');
    if (modelEl) modelEl.textContent = data.model || '-';
    
    const valEl = document.getElementById('result-value');
    if (valEl) valEl.textContent = formatNumber(data.result);
    
    const styleEl = document.getElementById('result-style');
    if (styleEl) styleEl.textContent = data.curve_style || '-';
    
    // Render Chart
    const ctx = document.getElementById('resultChart');
    if (ctx) {
        renderChart(ctx, data, '预测结果');
    }
}

function renderChart(ctx, data, label) {
    const { labels, values } = processChartData(data);
    
    if (ctx.chartInstance) {
        ctx.chartInstance.destroy();
    }
    
    ctx.chartInstance = new Chart(ctx, createChartConfig(labels, values, label));
}

// Show Dam Details Panel
function showDamDetails(point) {
    console.log('Showing details for point:', point);
    const defaultView = document.getElementById('default-right-view');
    const detailsView = document.getElementById('dam-details-view');
    const contentContainer = document.getElementById('dam-details-content');
    
    if (!defaultView || !detailsView || !contentContainer) {
        console.error('Dam details view elements not found');
        return;
    }
    
    // Helper to format values
    const fmt = (val, unit = '') => {
        if (val === undefined || val === null || val === '' || val === 'nan' || val === 'NaN' || val === 'None') {
            return '-';
        }
        return `${val} ${unit}`.trim();
    };

    // Populate Content
    const d = point.details || {};
    const infoItems = [
        { label: '名称', value: point.name },
        { label: '风险等级', value: point.risk, color: point.color },
        { label: '坝高', value: fmt(d.height, 'm') },
        { label: '坝宽', value: fmt(d.width, 'm') },
        { label: '库容', value: fmt(d.volume, '百万m³') },
        { label: '上游流量', value: fmt(d.inflow, 'm³/s') },
        { label: '坝体结构', value: fmt(d.dam_type) },
        { label: '形成时间', value: fmt(d.time) },
        { label: '地理位置', value: fmt(d.location) },
        { label: '溃决原因', value: fmt(d.cause) }
    ];
    
    let html = '';
    infoItems.forEach(item => {
        let valueHtml = `<span class="text-white text-right ml-2 break-words max-w-[150px]">${item.value}</span>`;
        if (item.label === '风险等级') {
            const colorMap = { 'red': 'text-red-500', 'yellow': 'text-yellow-500', 'green': 'text-green-500' };
            const textMap = { 'High': '高风险', 'Medium': '中风险', 'Low': '低风险' };
            const colorClass = colorMap[item.color] || 'text-white';
            const text = textMap[item.value] || item.value;
            valueHtml = `<span class="${colorClass} font-bold text-right ml-2">${text}</span>`;
        }
        
        html += `
            <div class="bg-slate-800/40 p-3 rounded border border-white/10 flex justify-between items-center">
                <span class="text-gray-400 text-sm whitespace-nowrap">${item.label}</span>
                ${valueHtml}
            </div>
        `;
    });
    
    contentContainer.innerHTML = html;
    
    // Switch Views
    defaultView.classList.add('hidden');
    detailsView.classList.remove('hidden');

    // Highlight the list item
    const allListItems = document.querySelectorAll('#monitoring-points-list > div');
    allListItems.forEach(item => {
        item.classList.remove('bg-blue-600/30', 'border-blue-500'); // Remove active style
        item.classList.add('bg-slate-800/40', 'border-white/5'); // Restore default
    });

    const targetItem = document.getElementById(`list-item-${point.name}`);
    if (targetItem) {
        targetItem.classList.remove('bg-slate-800/40', 'border-white/5');
        targetItem.classList.add('bg-blue-600/30', 'border-blue-500');
        targetItem.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
}

// Close Dam Details Panel
window.closeDamDetails = function() {
    const defaultView = document.getElementById('default-right-view');
    const detailsView = document.getElementById('dam-details-view');
    
    if (defaultView && detailsView) {
        detailsView.classList.add('hidden');
        defaultView.classList.remove('hidden');
    }
    
    // Remove highlight from list items
    const allListItems = document.querySelectorAll('#monitoring-points-list > div');
    allListItems.forEach(item => {
        item.classList.remove('bg-blue-600/30', 'border-blue-500');
        item.classList.add('bg-slate-800/40', 'border-white/5');
    });

    if (mapManager) {
        mapManager.deselectMarker();
    }
}

// Data Synchronization between Page 2 and Page 3
function setupDataSynchronization() {
    const commonFields = ['height', 'width', 'volume', 'material'];
    
    commonFields.forEach(field => {
        const page2El = document.getElementById(field);
        const page3El = document.getElementById('risk_' + field);
        
        if (page2El && page3El) {
            // Page 2 -> Page 3
            page2El.addEventListener('input', () => {
                page3El.value = page2El.value;
            });
            
            // Page 3 -> Page 2
            page3El.addEventListener('input', () => {
                page2El.value = page3El.value;
            });
        }
    });
}

// Stub for loadPrecomputedData
async function loadPrecomputedData() {
    try {
        const response = await fetch(`${API_BASE}/cases`);
        const data = await response.json();
        if (data.cases) precomputedData = data.cases;
    } catch (e) {
        console.warn('Failed to load precomputed data', e);
    }
}

// Stub for loadCaseData
async function loadCaseData() {
    console.log('Loading case data...');
    // Add logic here if needed for other case data
}

// AMap Initialization
window.initAMap = function() {
    console.log('Initializing AMap...');
    try {
        map = new AMap.Map('amap-container', {
            zoom: 4,
            center: [105.0, 35.0],
            viewMode: '3D',
            pitch: 30,
            layers: [
                new AMap.TileLayer.Satellite(),
                new AMap.TileLayer.RoadNet()
            ]
        });

        AMap.plugin(['AMap.Scale', 'AMap.ToolBar', 'AMap.ControlBar'], function() {
            map.addControl(new AMap.Scale());
            map.addControl(new AMap.ToolBar());
            map.addControl(new AMap.ControlBar());
        });
    } catch (e) {
        console.error('AMap init failed', e);
    }
}

// Chart Initialization
function initializeCharts() {
    // Chart initialization logic removed for water level monitoring
}

function setupChartListeners() {
    // Stub
}

function toggleFullscreen() {
    if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen();
    } else {
        if (document.exitFullscreen) {
            document.exitFullscreen();
        }
    }
}

function formatNumber(num) {
    if (num === undefined || num === null) return '-';
    return parseFloat(num).toFixed(2);
}

// Update Dashboard Chart (Restored from previous edits)
window.updateDashboardChart = function(data, chartId, containerPrefix) {
    const resultValueEl = document.getElementById(containerPrefix + 'result-value');
    if (resultValueEl) {
        let displayValue = data.peak_flow;
        if (displayValue === undefined) displayValue = data.breach_time;
        if (displayValue === undefined) displayValue = data.result;
        resultValueEl.textContent = formatNumber(displayValue);
    }
    
    const resultStyleEl = document.getElementById(containerPrefix + 'result-style');
    if (resultStyleEl) resultStyleEl.textContent = data.curve_style || '-';

    // Process Chart Data
    const { labels, values } = processChartData(data);
    if (labels.length === 0) return;

    // Update Chart
    const ctx = document.getElementById(chartId);
    if (ctx) {
        if (resultChartInstance) resultChartInstance.destroy();
        resultChartInstance = new Chart(ctx, createChartConfig(labels, values, `预测结果 - ${selectedModel || 'Custom'}`));
    }
}

function processChartData(data) {
    let labels = [];
    let values = [];

    if (data.chart_data && data.chart_data.x && data.chart_data.y) {
        const rawX = data.chart_data.x;
        const rawY = data.chart_data.y;
        labels = rawX.map(t => (t/3600).toFixed(1));
        values = rawY;
    } else {
        let peak = data.peak_flow;
        if (peak === undefined) peak = data.result;
        
        if (peak !== undefined) {
             const peakValue = parseFloat(peak) || 0;
             for (let i = 0; i <= 20; i++) {
                 labels.push(i);
                 values.push(peakValue * Math.exp(-Math.pow(i - 10, 2) / 10));
             }
        }
    }
    return { labels, values };
}

function createChartConfig(labels, values, label) {
    return {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: label,
                data: values,
                borderColor: '#00bfff',
                backgroundColor: 'rgba(0, 191, 255, 0.1)',
                borderWidth: 2,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false
        }
    };
}

// Load Risk Map Data from Excel
async function loadRiskMapData() {
    console.log('Loading risk map data...');
    try {
        const response = await fetch(`${API_BASE}/risk-map`);
        const data = await response.json();
        
        if (data.error) {
            console.error('Risk map data error:', data.error);
            return;
        }
        
        console.log(`Loaded ${data.total_points} risk points.`);
        const points = data.points;
        
        // Update Monitoring Points List in Right Panel
        // updateMonitoringList(points); // Removed as per user request to remove monitoring section

        if (!map) {
            console.error('Map not initialized when loading risk data');
            return;
        }

        // Clear existing markers if any (optional, for safety)
        map.clearMap();

        // Create markers
        const markers = [];
        let lastActiveMarkerDiv = null; // Track active marker
        
        // Statistics counters
        let stats = {
            low: 0,
            medium: 0,
            high: 0
        };

        // SVG Pin Template
        const getPinSvg = () => `
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:100%;">
                <path d="M12 2C7.58 2 4 5.58 4 10C4 15.54 12 22 12 22C12 22 20 15.54 20 10C20 5.58 16.42 2 12 2ZM12 13C10.34 13 9 11.66 9 10C9 8.34 10.34 7 12 7C13.66 7 15 8.34 15 10C15 11.66 13.66 13 12 13Z" stroke="white" stroke-width="1.5"/>
            </svg>
        `;

        points.forEach(point => {
            // Determine risk class and color for info window
            let riskClass = 'pin-low';
            let riskLabel = '低危险';
            let riskColor = '#22c55e';
            
            if (point.risk === 'Medium') {
                riskClass = 'pin-medium';
                riskLabel = '中危险';
                riskColor = '#eab308';
                stats.medium++;
            } else if (point.risk === 'High') {
                riskClass = 'pin-high';
                riskLabel = '高危险';
                riskColor = '#ef4444';
                stats.high++;
            } else {
                stats.low++;
            }
            
            // Create Custom Content Marker
            const markerDiv = document.createElement('div');
            markerDiv.className = `custom-pin ${riskClass}`;
            markerDiv.innerHTML = getPinSvg();
            
            const marker = new AMap.Marker({
                position: [point.lng, point.lat],
                content: markerDiv,
                offset: new AMap.Pixel(-12, -32), // Adjust anchor to bottom center
                zIndex: 100,
                extData: point,
                cursor: 'pointer'
            });
            
            // Info Window Content
            const content = `
                <div style="padding: 10px; color: #333; min-width: 200px;">
                    <h4 style="font-weight: bold; margin-bottom: 8px; border-bottom: 1px solid #eee; padding-bottom: 5px;">
                        ${point.name}
                    </h4>
                    <div style="font-size: 13px; line-height: 1.6;">
                        <p><strong>风险等级:</strong> <span style="color:${riskColor}; font-weight:bold;">${riskLabel}</span></p>
                        <p><strong>坝高:</strong> ${point.details.height ? point.details.height + ' m' : '-'}</p>
                        <p><strong>库容:</strong> ${point.details.volume ? point.details.volume + ' 百万m³' : '-'}</p>
                        <p><strong>流量:</strong> ${point.details.inflow ? point.details.inflow + ' m³/s' : '-'}</p>
                    </div>
                </div>
            `;
            
            const infoWindow = new AMap.InfoWindow({
                content: content,
                offset: new AMap.Pixel(0, -35)
            });
            
            // Interactive Events
            marker.on('click', () => {
                // Handle Active State
                if (lastActiveMarkerDiv) {
                    lastActiveMarkerDiv.classList.remove('active');
                }
                markerDiv.classList.add('active');
                lastActiveMarkerDiv = markerDiv;

                // Open Info Window
                infoWindow.open(map, marker.getPosition());
                
                // Zoom and Center
                map.setZoomAndCenter(12, marker.getPosition(), false, 800);
            });
            
            // Add hover effect via JS for z-index management
            marker.on('mouseover', () => {
                marker.setZIndex(999);
            });
            
            marker.on('mouseout', () => {
                if (!markerDiv.classList.contains('active')) {
                    marker.setZIndex(100);
                }
            });

            markers.push(marker);
        });
        
        // Add all markers to map
        map.add(markers);
        
        // Adjust map view to fit all points if there are any
        if (markers.length > 0) {
             map.setFitView(markers);
        }
        
        // Update Risk Statistics Panel
        updateRiskStatistics(stats);
        
    } catch (error) {
        console.error('Failed to load risk map data:', error);
    }
}

// Update Risk Statistics Panel and Charts
function updateRiskStatistics(stats) {
    const total = stats.low + stats.medium + stats.high;
    
    // Update Text Counts
    const lowEl = document.getElementById('stat-low-count');
    const mediumEl = document.getElementById('stat-medium-count');
    const highEl = document.getElementById('stat-high-count');
    
    if (lowEl) lowEl.textContent = stats.low;
    if (mediumEl) mediumEl.textContent = stats.medium;
    if (highEl) highEl.textContent = stats.high;
    
    // Create/Update Pie Charts
    createRiskPieChart('chart-low', stats.low, total, '#22c55e', '#14532d');
    createRiskPieChart('chart-medium', stats.medium, total, '#eab308', '#713f12');
    createRiskPieChart('chart-high', stats.high, total, '#ef4444', '#7f1d1d');
}

// Update Monitoring Points List (Right Panel)
function updateMonitoringList(points) {
    const container = document.getElementById('monitoring-points-list');
    if (!container) return;
    
    // Sort points by risk level (High > Medium > Low) for better visibility
    const riskOrder = { 'High': 3, 'Medium': 2, 'Low': 1 };
    const sortedPoints = [...points].sort((a, b) => {
        return (riskOrder[b.risk] || 0) - (riskOrder[a.risk] || 0);
    });
    
    let html = '';
    
    sortedPoints.forEach(point => {
        const d = point.details || {};
        const riskColorClass = point.risk === 'High' ? 'text-red-400 border-red-900/50' : 
                               point.risk === 'Medium' ? 'text-yellow-400 border-yellow-900/50' : 
                               'text-green-400 border-green-900/50';
        
        // Format features
        const volume = d.volume ? `${d.volume} <span class="text-xs text-gray-500">百万m³</span>` : '-';
        const time = d.time || '-';
        
        html += `
            <div id="list-item-${point.name}" class="bg-slate-800/40 p-3 rounded-lg border border-white/5 hover:bg-slate-800/60 transition-colors cursor-pointer group" onclick="focusOnPoint('${point.name}')">
                <div class="flex justify-between items-start mb-2">
                    <h4 class="text-white font-medium group-hover:text-cyan-400 transition-colors">${point.name}</h4>
                    <span class="text-xs font-bold px-2 py-0.5 rounded bg-opacity-20 ${riskColorClass.replace('border-', 'bg-').replace('/50', '')} ${riskColorClass.split(' ')[0]}">
                        ${point.risk === 'High' ? '高危' : point.risk === 'Medium' ? '中危' : '低危'}
                    </span>
                </div>
                <div class="grid grid-cols-2 gap-2 text-xs">
                    <div>
                        <span class="text-gray-500 block mb-0.5">堰塞体库容</span>
                        <span class="text-gray-200 font-mono">${volume}</span>
                    </div>
                    <div>
                        <span class="text-gray-500 block mb-0.5">形成/溃决时间</span>
                        <span class="text-gray-200 font-mono truncate" title="${time}">${time}</span>
                    </div>
                </div>
            </div>
        `;
    });
    
    container.innerHTML = html;
}

// Helper to focus map on a specific point by name
window.focusOnPoint = function(name) {
    if (!mapManager || !mapManager.markers) return;
    
    const targetMarker = mapManager.markers.find(m => {
        const ext = m.getExtData();
        return ext && ext.name === name;
    });
    
    if (targetMarker) {
        // Trigger click event on the marker to open info window and update details panel
        targetMarker.emit('click', { target: targetMarker });
    }
}

// Helper to create small pie charts
function createRiskPieChart(canvasId, value, total, color, emptyColor) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;
    
    // Destroy existing chart if any (to prevent memory leaks/glitches)
    const existingChart = Chart.getChart(ctx);
    if (existingChart) existingChart.destroy();
    
    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Current', 'Other'],
            datasets: [{
                data: [value, total - value],
                backgroundColor: [color, 'rgba(255, 255, 255, 0.1)'],
                borderWidth: 0,
                hoverOffset: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            cutout: '65%', // Thinner ring
            plugins: {
                legend: { display: false },
                tooltip: { 
                    enabled: true,
                    callbacks: {
                        label: function(context) {
                            const val = context.raw;
                            const percentage = ((val / total) * 100).toFixed(1) + '%';
                            return context.dataIndex === 0 ? `${percentage}` : '';
                        }
                    },
                    filter: function(tooltipItem) {
                        return tooltipItem.dataIndex === 0; // Only show tooltip for the colored part
                    }
                }
            },
            animation: {
                animateScale: true,
                animateRotate: true
            }
        }
    });
}
