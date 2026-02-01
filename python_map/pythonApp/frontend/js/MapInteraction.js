
class MapInteraction {
    constructor(containerId, apiBase) {
        this.containerId = containerId;
        this.apiBase = apiBase;
        this.map = null;
        this.markers = [];
        this.lastActiveMarkerDiv = null;
        this.onPointSelected = null; // Callback function
        this.onMapClick = null; // Callback for map background click
    }

    // Initialize the map
    init() {
        console.log('Initializing MapInteraction...');
        try {
            // Check if AMap is loaded
            if (typeof AMap === 'undefined') {
                console.error('AMap library not loaded!');
                return false;
            }

            this.map = new AMap.Map(this.containerId, {
                zoom: 4,
                center: [104.2, 35.8], // Center of China
                viewMode: '3D',
                pitch: 30,
                layers: [
                    new AMap.TileLayer.Satellite(),
                    new AMap.TileLayer.RoadNet()
                ]
            });

            const self = this;
            AMap.plugin(['AMap.Scale', 'AMap.ToolBar', 'AMap.ControlBar'], function() {
                self.map.addControl(new AMap.Scale());
                self.map.addControl(new AMap.ToolBar());
                self.map.addControl(new AMap.ControlBar());
            });
            
            // Add map click listener for deselection
            this.map.on('click', () => {
                self.deselectMarker();
                if (self.onMapClick) {
                    self.onMapClick();
                }
            });
            
            return true;
        } catch (e) {
            console.error('Map initialization failed:', e);
            return false;
        }
    }

    // Set callback for when a point is selected
    setSelectionCallback(callback) {
        this.onPointSelected = callback;
    }
    
    // Set callback for map background click
    setMapClickCallback(callback) {
        this.onMapClick = callback;
    }
    
    // Deselect current marker
    deselectMarker() {
        if (this.lastActiveMarkerDiv) {
            this.lastActiveMarkerDiv.classList.remove('active');
            this.lastActiveMarkerDiv = null;
        }
        if (this.map) {
            this.map.clearInfoWindow();
        }
    }

    // Load risk map data from API
    async loadRiskData() {
        if (!this.map) return;
        
        console.log('Loading risk map data...');
        try {
            const response = await fetch(`${this.apiBase}/risk-map`);
            const data = await response.json();
            
            if (data.error) {
                console.error('Risk map data error:', data.error);
                return;
            }
            
            console.log(`Loaded ${data.total_points} risk points.`);
            this.renderMarkers(data.points);
            this.updateRiskStatistics(data.points);
            
        } catch (error) {
            console.error('Failed to load risk map data:', error);
        }
    }

    // Render markers on the map
    renderMarkers(points) {
        this.map.clearMap();
        this.markers = [];
        this.lastActiveMarkerDiv = null;

        // SVG Pin Template
        const getPinSvg = () => `
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:100%;">
                <path d="M12 2C7.58 2 4 5.58 4 10C4 15.54 12 22 12 22C12 22 20 15.54 20 10C20 5.58 16.42 2 12 2ZM12 13C10.34 13 9 11.66 9 10C9 8.34 10.34 7 12 7C13.66 7 15 8.34 15 10C15 11.66 13.66 13 12 13Z" stroke="white" stroke-width="1.5"/>
            </svg>
        `;

        points.forEach(point => {
            let riskClass = 'pin-low';
            let riskLabel = '低危险';
            let riskColor = '#22c55e';
            
            if (point.risk === 'Medium') {
                riskClass = 'pin-medium';
                riskLabel = '中危险';
                riskColor = '#eab308';
            } else if (point.risk === 'High') {
                riskClass = 'pin-high';
                riskLabel = '高危险';
                riskColor = '#ef4444';
            }
            
            const markerDiv = document.createElement('div');
            markerDiv.className = `custom-pin ${riskClass}`;
            markerDiv.innerHTML = getPinSvg();
            
            const marker = new AMap.Marker({
                position: [point.lng, point.lat],
                content: markerDiv,
                offset: new AMap.Pixel(-12, -32),
                zIndex: 100,
                extData: point,
                cursor: 'pointer'
            });
            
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
            
            marker.on('click', () => {
                // Check if clicking the same marker (Toggle logic)
                if (this.lastActiveMarkerDiv === markerDiv) {
                    this.deselectMarker();
                    if (this.onMapClick) {
                        this.onMapClick(); // Trigger deselect callback
                    }
                    return;
                }

                if (this.lastActiveMarkerDiv) {
                    this.lastActiveMarkerDiv.classList.remove('active');
                }
                markerDiv.classList.add('active');
                this.lastActiveMarkerDiv = markerDiv;

                infoWindow.open(this.map, marker.getPosition());
                this.map.setZoomAndCenter(12, marker.getPosition(), false, 800);
                
                // Trigger callback to CalculationService
                if (this.onPointSelected) {
                    this.onPointSelected(point);
                }
            });
            
            marker.on('mouseover', () => marker.setZIndex(999));
            marker.on('mouseout', () => {
                if (!markerDiv.classList.contains('active')) marker.setZIndex(100);
            });

            this.markers.push(marker);
        });
        
        this.map.add(this.markers);
        if (this.markers.length > 0) this.map.setFitView(this.markers);
    }

    // Update statistics on the UI
    updateRiskStatistics(points) {
        let stats = { low: 0, medium: 0, high: 0 };
        points.forEach(p => {
            if (p.risk === 'Medium') stats.medium++;
            else if (p.risk === 'High') stats.high++;
            else stats.low++;
        });
        
        const total = stats.low + stats.medium + stats.high;
        
        const updateCount = (id, val) => {
            const el = document.getElementById(id);
            if (el) el.textContent = val;
        };
        
        updateCount('stat-low-count', stats.low);
        updateCount('stat-medium-count', stats.medium);
        updateCount('stat-high-count', stats.high);
        
        if (typeof window.createRiskPieChart === 'function') {
            window.createRiskPieChart('chart-low', stats.low, total, '#22c55e', '#14532d');
            window.createRiskPieChart('chart-medium', stats.medium, total, '#eab308', '#713f12');
            window.createRiskPieChart('chart-high', stats.high, total, '#ef4444', '#7f1d1d');
        }
    }
}
