import time
from typing import Dict, Any, Optional
import pandas as pd
from langchain_experimental.agents import create_pandas_dataframe_agent
from langchain.agents.agent_types import AgentType
from langchain.chat_models import ChatOpenAI, ChatCohere
from langchain.memory import ConversationSummaryMemory
from langchain.callbacks import get_openai_callback
import json
import re
from config import config
from prompts import FINANCIAL_ANALYST_PREFIX, VISUALIZATION_PROMPT, PREDICTION_PROMPT

class FinancialAnalystAgent:
    def __init__(self, use_openai: bool = False):
        """Initialize the Financial Analyst Agent"""
        if use_openai and config.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                temperature=config.LLM_TEMPERATURE,
                model_name="gpt-4",
                openai_api_key=config.OPENAI_API_KEY
            )
        else:
            self.llm = ChatCohere(
                model="command-r-plus",
                cohere_api_key=config.COHERE_API_KEY,
                temperature=config.LLM_TEMPERATURE
            )
        
        self.memory = ConversationSummaryMemory(llm=self.llm)
        self.agent = None
        self.df = None

    def _execute_agent(self, prompt: str) -> str:
        """Execute the agent and normalize the response into plain text."""
        result = self.agent.invoke({"input": prompt})
        if isinstance(result, dict):
            return str(result.get("output", result))
        return str(result)
        
    def setup_agent(self, df: pd.DataFrame):
        """Setup pandas dataframe agent with the data"""
        self.df = df
        
        column_info = self._get_column_info()
        data_sample = df.head(3).to_string()
        
        prefix = FINANCIAL_ANALYST_PREFIX.format(
            column_info=column_info,
            data_sample=data_sample
        )
        
        self.agent = create_pandas_dataframe_agent(
            llm=self.llm,
            df=df,
            prefix=prefix,
            verbose=True,
            agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            max_iterations=config.MAX_ITERATIONS,
            early_stopping_method="generate",
            return_intermediate_steps=True,
            agent_executor_kwargs={
                "handle_parsing_errors": True
            }
        )
    
    def _get_column_info(self) -> str:
        """Get formatted column information"""
        info = []
        for col in self.df.columns:
            dtype = str(self.df[col].dtype)
            non_null = self.df[col].notna().sum()
            unique = self.df[col].nunique()
            info.append(f"- {col}: {dtype} ({non_null} non-null, {unique} unique)")
        return "\n".join(info)
    
    def analyze(self, question: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Run analysis on the data"""
        if self.agent is None:
            return {
                "error": "Agent not initialized. Please upload data first.",
                "success": False
            }
        
        start_time = time.time()
        
        try:
            if context:
                question = f"Context: {json.dumps(context)}\n\nQuestion: {question}"
            
            response = self._execute_agent(question)
            
            sql_equivalent = self._extract_code(response)
            
            chart_data = None
            if any(word in question.lower() for word in ['plot', 'chart', 'graph', 'visualize', 'show']):
                chart_data = self._generate_visualization(question, response)
            
            suggestions = self._generate_suggestions(question, response)
            
            processing_time = time.time() - start_time
            
            return {
                "success": True,
                "answer": response,
                "sql_equivalent": sql_equivalent,
                "chart": chart_data,
                "suggestions": suggestions,
                "processing_time": processing_time,
                "confidence": 0.85
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "processing_time": time.time() - start_time
            }
    
    def _extract_code(self, response: str) -> Optional[str]:
        """Extract code or pandas operations from response"""
        code_pattern = r'```(?:python|sql)?\n(.*?)\n```'
        matches = re.findall(code_pattern, response, re.DOTALL)
        
        if matches:
            return matches[0]
        
        pandas_pattern = r'df\[.*?\]|df\..*?\(.*?\)'
        pandas_matches = re.findall(pandas_pattern, response)
        
        if pandas_matches:
            return '\n'.join(pandas_matches)
        
        return None
    
    def _generate_visualization(self, question: str, response: str) -> Optional[Dict]:
        """Generate visualization based on the analysis"""
        try:
            viz_prompt = f"{VISUALIZATION_PROMPT}\n\nQuestion: {question}\n\nAnalysis: {response}"
            viz_spec = self.llm.predict(viz_prompt)
            
            return {"type": "auto", "spec": viz_spec}
        except:
            return None
    
    def _generate_suggestions(self, question: str, response: str) -> list:
        """Generate follow-up question suggestions"""
        suggestions_prompt = f"""
        Based on this question: {question}
        And this analysis: {response[:500]}
        
        Suggest 3 follow-up questions for deeper analysis.
        Return as JSON array.
        """
        
        try:
            suggestions = self.llm.predict(suggestions_prompt)
            import json
            return json.loads(suggestions)
        except:
            return [
                "What are the underlying factors driving this trend?",
                "How does this compare to the previous period?",
                "Can you break this down by category?"
            ]
    
    def predict(self, target: str, timeframe: str) -> Dict[str, Any]:
        """Make predictions based on historical data"""
        if self.df is None:
            return {"error": "No data loaded", "success": False}
        
        try:
            prediction_prompt = f"""
            {PREDICTION_PROMPT}
            
            Target: Predict {target}
            Timeframe: {timeframe}
            
            Use the available data to make a prediction.
            """
            
            response = self._execute_agent(prediction_prompt)
            
            return {
                "success": True,
                "prediction": response,
                "target": target,
                "timeframe": timeframe
            }
        except Exception as e:
            return {"success": False, "error": str(e)}