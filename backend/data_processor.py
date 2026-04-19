import pandas as pd
import numpy as np
from pathlib import Path
import hashlib
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import plotly.graph_objs as go
import plotly.utils

class DataProcessor:
    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.file_hash: Optional[str] = None
        
    def load_file(self, file_path: Path) -> Dict[str, Any]:
        """Load and validate financial data file"""
        try:
            if file_path.suffix.lower() == '.csv':
                self.df = pd.read_csv(file_path)
            else:
                self.df = pd.read_excel(file_path)
            
            self.file_hash = self._generate_file_hash(file_path)
            
            self._detect_date_columns()
            
            self._detect_financial_columns()
            
            info = self.get_data_info()
            
            return {
                "success": True,
                "info": info,
                "insights": self.get_initial_insights()
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _generate_file_hash(self, file_path: Path) -> str:
        """Generate unique hash for file caching"""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            buf = f.read(65536)
            hasher.update(buf)
        return hasher.hexdigest()
    
    def _detect_date_columns(self):
        """Automatically detect and parse date columns"""
        for col in self.df.columns:
            if self.df[col].dtype == 'object':
                try:
                    self.df[col] = pd.to_datetime(self.df[col])
                except:
                    pass
    
    def _detect_financial_columns(self):
        """Detect columns with financial data"""
        financial_keywords = ['price', 'amount', 'cost', 'revenue', 'profit', 
                            'expense', 'salary', 'budget', 'tax', 'fee']
        
        self.financial_columns = []
        for col in self.df.columns:
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in financial_keywords):
                self.financial_columns.append(col)
                try:
                    self.df[col] = pd.to_numeric(self.df[col].astype(str).str.replace('[$,]', '', regex=True))
                except:
                    pass
    
    def get_data_info(self) -> Dict[str, Any]:
        """Get comprehensive data information"""
        return {
            "rows": len(self.df),
            "columns": len(self.df.columns),
            "column_names": self.df.columns.tolist(),
            "data_types": {col: str(dtype) for col, dtype in self.df.dtypes.items()},
            "memory_usage": float(self.df.memory_usage(deep=True).sum() / 1024 / 1024),
            "financial_columns": self.financial_columns,
            "date_columns": [col for col in self.df.columns if pd.api.types.is_datetime64_any_dtype(self.df[col])],
            "numeric_columns": self.df.select_dtypes(include=[np.number]).columns.tolist(),
            "missing_values": self.df.isnull().sum().to_dict()
        }
    
    def get_initial_insights(self) -> Dict[str, Any]:
        """Generate initial insights from the data"""
        insights = {
            "summary_statistics": {},
            "anomalies": [],
            "trends": [],
            "correlations": {}
        }
        
        numeric_df = self.df.select_dtypes(include=[np.number])
        if not numeric_df.empty:
            insights["summary_statistics"] = {
                col: {
                    "mean": float(numeric_df[col].mean()),
                    "median": float(numeric_df[col].median()),
                    "std": float(numeric_df[col].std()),
                    "min": float(numeric_df[col].min()),
                    "max": float(numeric_df[col].max()),
                    "q25": float(numeric_df[col].quantile(0.25)),
                    "q75": float(numeric_df[col].quantile(0.75))
                }
                for col in numeric_df.columns[:10]
            }
            
            for col in numeric_df.columns:
                Q1 = numeric_df[col].quantile(0.25)
                Q3 = numeric_df[col].quantile(0.75)
                IQR = Q3 - Q1
                outliers = numeric_df[(numeric_df[col] < Q1 - 1.5 * IQR) | 
                                     (numeric_df[col] > Q3 + 1.5 * IQR)]
                if len(outliers) > 0:
                    insights["anomalies"].append({
                        "column": col,
                        "outlier_count": len(outliers),
                        "outlier_percentage": round(len(outliers) / len(self.df) * 100, 2)
                    })
            
            if len(numeric_df.columns) > 1:
                corr_matrix = numeric_df.corr()
                high_corr = []
                for i in range(len(corr_matrix.columns)):
                    for j in range(i+1, len(corr_matrix.columns)):
                        if abs(corr_matrix.iloc[i, j]) > 0.7:
                            high_corr.append({
                                "var1": corr_matrix.columns[i],
                                "var2": corr_matrix.columns[j],
                                "correlation": round(corr_matrix.iloc[i, j], 3)
                            })
                insights["correlations"] = high_corr[:5]
        
        return insights
    
    def create_visualization(self, query: str, data: pd.DataFrame = None) -> Dict[str, Any]:
        """Create Plotly visualization based on query"""
        if data is None:
            data = self.df
        
        if "trend" in query.lower() or "over time" in query.lower():
            return self._create_line_chart(data)
        elif "compare" in query.lower() or "vs" in query.lower():
            return self._create_bar_chart(data)
        elif "distribution" in query.lower() or "spread" in query.lower():
            return self._create_histogram(data)
        else:
            return self._create_bar_chart(data)
    
    def _create_line_chart(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Create a line chart"""
        date_cols = [col for col in data.columns if pd.api.types.is_datetime64_any_dtype(data[col])]
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        
        if not date_cols or not numeric_cols:
            return {}
        
        x_col = date_cols[0]
        y_col = numeric_cols[0]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=data[x_col],
            y=data[y_col],
            mode='lines+markers',
            name=y_col
        ))
        
        fig.update_layout(
            title=f"{y_col} over {x_col}",
            xaxis_title=x_col,
            yaxis_title=y_col,
            hovermode='x unified'
        )
        
        return json.loads(plotly.utils.PlotlyJSONEncoder().encode(fig))
    
    def _create_bar_chart(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Create a bar chart"""
        cat_cols = data.select_dtypes(include=['object']).columns.tolist()
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        
        if not cat_cols or not numeric_cols:
            return {}
        
        x_col = cat_cols[0]
        y_col = numeric_cols[0]
        
        plot_data = data.groupby(x_col)[y_col].sum().reset_index()
        
        fig = go.Figure([go.Bar(
            x=plot_data[x_col],
            y=plot_data[y_col],
            text=plot_data[y_col],
            textposition='auto',
        )])
        
        fig.update_layout(
            title=f"{y_col} by {x_col}",
            xaxis_title=x_col,
            yaxis_title=y_col
        )
        
        return json.loads(plotly.utils.PlotlyJSONEncoder().encode(fig))
    
    def _create_histogram(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Create a histogram"""
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        
        if not numeric_cols:
            return {}
        
        col = numeric_cols[0]
        
        fig = go.Figure([go.Histogram(
            x=data[col],
            nbinsx=30,
            name=col
        )])
        
        fig.update_layout(
            title=f"Distribution of {col}",
            xaxis_title=col,
            yaxis_title="Frequency"
        )
        
        return json.loads(plotly.utils.PlotlyJSONEncoder().encode(fig))