#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database Utility Module
Handles SQLite database operations for storing case data and prediction results.
"""

import sqlite3
import json
import os
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

# Database path
DB_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "data"
DB_PATH = DB_DIR / "dam_breach.db"

def init_db():
    """Initialize the database and create tables if they don't exist."""
    try:
        if not DB_DIR.exists():
            DB_DIR.mkdir(parents=True)
            
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        # Create predictions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id INTEGER,
                model_name TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                status TEXT,
                peak_flow REAL,
                breach_time REAL,
                curve_style TEXT,
                parameters TEXT, -- JSON string
                chart_data TEXT, -- JSON string
                error_msg TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {DB_PATH}")
        return True
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False

def save_prediction(model_name, params, result, status='success', error_msg=None):
    """
    Save prediction result to database.
    
    Args:
        model_name (str): Name of the model
        params (dict): Input parameters
        result (dict): Prediction result
        status (str): 'success' or 'failure'
        error_msg (str): Error message if failed
    """
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        
        # Extract key metrics
        peak_flow = result.get('peak_flow') if result else None
        breach_time = result.get('breach_time') if result else None
        curve_style = str(result.get('curve_style')) if result else None
        
        # Serialize complex data
        params_json = json.dumps(params, ensure_ascii=False)
        chart_data_json = json.dumps(result.get('chart_data', {}), ensure_ascii=False) if result else '{}'
        
        # Case ID - try to find from params or default to 0 (ad-hoc run)
        case_id = params.get('case_id', 0)
        
        cursor.execute('''
            INSERT INTO predictions 
            (case_id, model_name, timestamp, status, peak_flow, breach_time, curve_style, parameters, chart_data, error_msg)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (case_id, model_name, timestamp, status, peak_flow, breach_time, curve_style, params_json, chart_data_json, error_msg))
        
        conn.commit()
        conn.close()
        logger.info(f"Saved prediction for {model_name}")
        return True
    except Exception as e:
        logger.error(f"Error saving prediction: {e}")
        return False

def get_latest_prediction(case_id=None, model_name=None):
    """
    Get the latest prediction result.
    
    Args:
        case_id (int, optional): Filter by case ID
        model_name (str, optional): Filter by model name
        
    Returns:
        dict: Prediction result or None
    """
    try:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT * FROM predictions WHERE status='success'"
        params = []
        
        if case_id is not None:
            query += " AND case_id = ?"
            params.append(case_id)
            
        if model_name:
            query += " AND model_name = ?"
            params.append(model_name)
            
        query += " ORDER BY id DESC LIMIT 1"
        
        cursor.execute(query, tuple(params))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            result = dict(row)
            # Parse JSON fields
            if result['parameters']:
                result['parameters'] = json.loads(result['parameters'])
            if result['chart_data']:
                result['chart_data'] = json.loads(result['chart_data'])
            return result
        return None
    except Exception as e:
        logger.error(f"Error getting latest prediction: {e}")
        return None

# Initialize on import
init_db()
