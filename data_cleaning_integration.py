#python3
# -*- coding: utf-8 -*-
"""
数据清洗与集成项目：基于NLP和LLM技术
针对脑膜炎球菌B疫苗相关数据的智能清洗与集成


"""

import pandas as pd
import numpy as np
import re
import json
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# 用于NLP处理
try:
    import spacy
    nlp = spacy.load('en_core_web_sm')
except:
    print("注意: spaCy未安装或模型未下载，部分NLP功能将受限")
    nlp = None

# 用于可视化
import matplotlib.pyplot as plt
import seaborn as sns
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


class DataCleaner:
    """数据清洗类 - 使用传统NLP方法"""
    
    def __init__(self):
        self.cleaning_log = []
        
    def log_operation(self, operation: str, details: str):
        """记录清洗操作"""
        self.cleaning_log.append({
            'timestamp': datetime.now().isoformat(),
            'operation': operation,
            'details': details
        })
        print(f"[清洗日志] {operation}: {details}")
    
    def standardize_dates(self, df: pd.DataFrame, date_columns: List[str]) -> pd.DataFrame:
        """标准化日期格式"""
        df = df.copy()
        for col in date_columns:
            if col in df.columns:
                # 尝试转换为标准日期格式
                df[col] = pd.to_datetime(df[col], errors='coerce')
                non_null_count = df[col].notna().sum()
                self.log_operation(f"日期标准化", f"列 {col}: {non_null_count} 个有效日期")
        return df
    
    def clean_text_fields(self, df: pd.DataFrame, text_columns: List[str]) -> pd.DataFrame:
        """清洗文本字段"""
        df = df.copy()
        for col in text_columns:
            if col in df.columns:
                # 去除多余空白
                df[col] = df[col].astype(str).str.strip()
                # 替换多个空格为单个空格
                df[col] = df[col].str.replace(r'\s+', ' ', regex=True)
                # 去除特殊字符
                df[col] = df[col].str.replace(r'[\r\n\t]', ' ', regex=True)
                self.log_operation(f"文本清洗", f"列 {col}: 完成去空白和特殊字符")
        return df
    
    def extract_age_info(self, age_str: str) -> Optional[int]:
        """从年龄字符串中提取数值"""
        if pd.isna(age_str) or age_str == 'N/A':
            return None
        
        # 提取数字
        match = re.search(r'(\d+)', str(age_str))
        if match:
            age = int(match.group(1))
            # 如果是月份，转换为年
            if 'Month' in str(age_str):
                age = age / 12
            return age
        return None
    
    def standardize_age_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化年龄列"""
        df = df.copy()
        if 'Min_Age' in df.columns:
            df['Min_Age_Years'] = df['Min_Age'].apply(self.extract_age_info)
            self.log_operation("年龄标准化", f"Min_Age: 提取了 {df['Min_Age_Years'].notna().sum()} 个有效值")
        
        if 'Max_Age' in df.columns:
            df['Max_Age_Years'] = df['Max_Age'].apply(self.extract_age_info)
            self.log_operation("年龄标准化", f"Max_Age: 提取了 {df['Max_Age_Years'].notna().sum()} 个有效值")
        
        return df
    
    def extract_country_list(self, country_str: str) -> List[str]:
        """从国家字符串中提取国家列表"""
        if pd.isna(country_str):
            return []
        
        # 分割并清理
        countries = str(country_str).split(',')
        countries = [c.strip() for c in countries if c.strip()]
        return countries
    
    def standardize_phase(self, phase_str: str) -> str:
        """标准化临床试验阶段"""
        if pd.isna(phase_str) or phase_str == 'N/A':
            return 'UNKNOWN'
        
        phase_str = str(phase_str).upper()
        
        # 标准化阶段名称
        phase_mapping = {
            'PHASE1': 'PHASE_1',
            'PHASE2': 'PHASE_2',
            'PHASE3': 'PHASE_3',
            'PHASE4': 'PHASE_4',
            'PHASE 1': 'PHASE_1',
            'PHASE 2': 'PHASE_2',
            'PHASE 3': 'PHASE_3',
            'PHASE 4': 'PHASE_4',
        }
        
        for old, new in phase_mapping.items():
            phase_str = phase_str.replace(old, new)
        
        return phase_str
    
    def handle_missing_values(self, df: pd.DataFrame, strategy: Dict[str, str]) -> pd.DataFrame:
        """处理缺失值
        
        strategy: 字典，键为列名，值为处理策略 ('drop', 'fill_na', 'fill_unknown')
        """
        df = df.copy()
        for col, method in strategy.items():
            if col not in df.columns:
                continue
            
            missing_count = df[col].isna().sum()
            
            if method == 'drop':
                df = df.dropna(subset=[col])
                self.log_operation("缺失值处理", f"列 {col}: 删除了 {missing_count} 行")
            elif method == 'fill_na':
                df[col] = df[col].fillna('N/A')
                self.log_operation("缺失值处理", f"列 {col}: 填充 {missing_count} 个缺失值为 'N/A'")
            elif method == 'fill_unknown':
                df[col] = df[col].fillna('UNKNOWN')
                self.log_operation("缺失值处理", f"列 {col}: 填充 {missing_count} 个缺失值为 'UNKNOWN'")
        
        return df


class LLMEnhancedCleaner:
    """基于LLM的增强数据清洗类"""
    
    def __init__(self, use_real_llm: bool = False):
        """
        初始化LLM清洗器
        
        参数:
            use_real_llm: 是否使用真实的LLM（需要安装Ollama并下载模型）
        """
        self.use_real_llm = use_real_llm
        self.processing_log = []
        
        if use_real_llm:
            try:
                import ollama
                self.client = ollama.Client()
                self.model = "llama3.2"  # 使用Llama3.2模型
                print(f"✓ LLM客户端初始化成功，使用模型: {self.model}")
            except Exception as e:
                print(f"⚠ LLM初始化失败: {e}")
                print("  将使用模拟模式")
                self.use_real_llm = False
    
    def call_llm(self, prompt: str, max_tokens: int = 500) -> str:
        """调用LLM进行处理"""
        if not self.use_real_llm:
            return self._simulate_llm_response(prompt)
        
        try:
            response = self.client.chat(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                options={
                    'num_predict': max_tokens,
                    'temperature': 0,  # 添加这个，让输出更稳定
                    'top_p': 0.9
                }
            )
            print(f"调试信息 - LLM响应: {response}")
            # 处理DeepSeek-R1的特殊格式
            msg = response['message']
            
            # 优先使用content，如果为空则使用thinking
            result = msg.get('content', '').strip()
            if not result:
                result = msg.get('thinking', '').strip()
            
            # 移除<think>标签
            result = result.replace('<think>', '').replace('</think>', '')
            
            # 只保留最后一行（通常是实际答案）
            lines = [l.strip() for l in result.split('\n') if l.strip()]
            if lines:
                result = lines[-1]
            
            return result
            
        except Exception as e:
            print(f"LLM调用失败: {e}")
            return self._simulate_llm_response(prompt)
    def _simulate_llm_response(self, prompt: str) -> str:
        """模拟LLM响应（用于演示）"""
        # 这里实现简单的规则基础模拟
        if "classify" in prompt.lower() and "status" in prompt.lower():
            return "ONGOING"
        elif "extract" in prompt.lower() and "vaccine" in prompt.lower():
            return "Bexsero, 4CMenB"
        elif "summarize" in prompt.lower():
            return "This is a clinical trial studying meningococcal B vaccine safety and efficacy."
        else:
            return "Processed by simulated LLM"
    
    def classify_trial_status(self, status_text: str) -> str:
        """使用LLM分类试验状态"""
        prompt = f"""Classify the following clinical trial status into one of these categories:
ONGOING, COMPLETED, SUSPENDED, TERMINATED, UNKNOWN

Status text: {status_text}

Return only the category name."""
        
        response = self.call_llm(prompt, max_tokens=50)
        
        # 提取分类结果
        valid_statuses = ['ONGOING', 'COMPLETED', 'SUSPENDED', 'TERMINATED', 'UNKNOWN']
        for status in valid_statuses:
            if status in response.upper():
                return status
        
        return 'UNKNOWN'
    def extract_vaccine_names(self, text: str) -> List[str]:
        """使用LLM从文本中提取疫苗名称"""
        if pd.isna(text) or len(str(text).strip()) == 0:
            return []
        
        prompt = f"""Extract ONLY vaccine names from this text. 
    Return ONLY the vaccine names as a comma-separated list, nothing else.
    Do not include explanations or thinking process.

    Text: {text[:500]}

    Answer (vaccine names only):"""
        
        response = self.call_llm(prompt, max_tokens=100)
        
        # 解析响应
        vaccine_names = [name.strip() for name in response.split(',')]
        vaccine_names = [name for name in vaccine_names 
                        if len(name) > 2 and len(name) < 50 
                        and not name.startswith('<')]  # 过滤掉<think>等标签
        
        return vaccine_names[:5]
    
    def generate_summary(self, text: str, max_length: int = 200) -> str:
        """使用LLM生成摘要"""
        if pd.isna(text) or len(str(text).strip()) == 0:
            return "No summary available"
        
        prompt = f"""Summarize the following clinical trial description in {max_length} words or less.
Focus on the key objectives and methods.

Description: {text[:1000]}

Summary:"""
        
        response = self.call_llm(prompt, max_tokens=300)
        return response.strip()
    
    def standardize_country_names(self, country_list: List[str]) -> List[str]:
        """使用LLM标准化国家名称"""
        if not country_list:
            return []
        
        countries_str = ", ".join(country_list)
        prompt = f"""Standardize the following country names to their official English names.
Return as a comma-separated list.

Countries: {countries_str}

Standardized names:"""
        
        response = self.call_llm(prompt, max_tokens=200)
        
        standardized = [name.strip() for name in response.split(',')]
        return standardized


class DataIntegrator:
    """数据集成类"""
    
    def __init__(self):
        self.integration_log = []
    
    def log_integration(self, operation: str, details: str):
        """记录集成操作"""
        self.integration_log.append({
            'timestamp': datetime.now().isoformat(),
            'operation': operation,
            'details': details
        })
        print(f"[集成日志] {operation}: {details}")
    
    def merge_trial_datasets(self, 
                            clinical_df: pd.DataFrame, 
                            vaccine_df: pd.DataFrame) -> pd.DataFrame:
        """合并临床试验数据集"""
        # 基于NCT_ID合并
        merged = clinical_df.merge(
            vaccine_df,
            on='NCT_ID',
            how='outer',
            suffixes=('_clinical', '_vaccine')
        )
        
        self.log_integration("数据合并", 
                           f"合并后数据集大小: {merged.shape}, "
                           f"来自clinical: {len(clinical_df)}, "
                           f"来自vaccine: {len(vaccine_df)}")
        
        return merged
    
    def create_unified_schema(self, merged_df: pd.DataFrame) -> pd.DataFrame:
        """创建统一的数据模式"""
        unified = pd.DataFrame()
        
        # 选择和重命名关键列
        column_mapping = {
            'NCT_ID': 'trial_id',
            'Title_clinical': 'title',
            'Status': 'status',
            'Phase': 'phase',
            'Start_Date': 'start_date',
            'Completion_Date': 'completion_date',
            'Enrollment': 'enrollment',
            'Sponsor': 'sponsor',
            'Countries': 'countries',
            'Min_Age_Years': 'min_age',
            'Max_Age_Years': 'max_age',
            'Summary': 'summary'
        }
        
        for old_col, new_col in column_mapping.items():
            if old_col in merged_df.columns:
                unified[new_col] = merged_df[old_col]
            elif old_col.replace('_clinical', '_vaccine') in merged_df.columns:
                unified[new_col] = merged_df[old_col.replace('_clinical', '_vaccine')]
        
        self.log_integration("模式统一", f"创建统一模式，包含 {len(unified.columns)} 列")
        
        return unified
    
    def deduplicate_records(self, df: pd.DataFrame, key_column: str = 'trial_id') -> pd.DataFrame:
        """去重"""
        original_size = len(df)
        df_dedup = df.drop_duplicates(subset=[key_column], keep='first')
        removed = original_size - len(df_dedup)
        
        self.log_integration("去重", f"移除 {removed} 条重复记录")
        
        return df_dedup
    
    def enrich_with_literature(self, 
                               trials_df: pd.DataFrame,
                               literature_df: pd.DataFrame) -> pd.DataFrame:
        """用文献数据丰富试验数据"""
        # 这里实现简单的关联逻辑
        # 实际应用中可能需要更复杂的匹配算法
        
        trials_enriched = trials_df.copy()
        trials_enriched['related_publications_count'] = 0
        
        # 统计每个试验相关的文献数量（简化版）
        for idx, row in trials_enriched.iterrows():
            if pd.notna(row.get('title')):
                # 简单的关键词匹配
                related = literature_df[
                    literature_df['Title'].str.contains(
                        'meningococcal', case=False, na=False
                    )
                ]
                trials_enriched.at[idx, 'related_publications_count'] = len(related)
        
        self.log_integration("文献丰富", 
                           f"添加了文献计数信息，平均每个试验关联 "
                           f"{trials_enriched['related_publications_count'].mean():.1f} 篇文献")
        
        return trials_enriched


class DataQualityAnalyzer:
    """数据质量分析类"""
    
    def __init__(self):
        self.metrics = {}
    
    def calculate_completeness(self, df: pd.DataFrame) -> Dict[str, float]:
        """计算完整性"""
        completeness = {}
        for col in df.columns:
            non_null = df[col].notna().sum()
            completeness[col] = (non_null / len(df)) * 100
        
        return completeness
    
    def calculate_consistency(self, df: pd.DataFrame) -> Dict[str, any]:
        """计算一致性"""
        consistency = {}
        
        # 日期一致性
        if 'start_date' in df.columns and 'completion_date' in df.columns:
            valid_dates = df[
                (df['start_date'].notna()) & 
                (df['completion_date'].notna()) &
                (df['start_date'] <= df['completion_date'])
            ]
            consistency['date_consistency'] = (len(valid_dates) / len(df)) * 100
        
        # 年龄一致性
        if 'min_age' in df.columns and 'max_age' in df.columns:
            valid_ages = df[
                (df['min_age'].notna()) & 
                (df['max_age'].notna()) &
                (df['min_age'] <= df['max_age'])
            ]
            consistency['age_consistency'] = (len(valid_ages) / len(df)) * 100
        
        return consistency
    
    def generate_quality_report(self, df: pd.DataFrame) -> Dict:
        """生成质量报告"""
        report = {
            'total_records': len(df),
            'total_columns': len(df.columns),
            'completeness': self.calculate_completeness(df),
            'consistency': self.calculate_consistency(df),
            'duplicate_rate': (len(df) - len(df.drop_duplicates())) / len(df) * 100
        }
        
        return report
    
    def visualize_quality(self, report: Dict, output_path: str):
        """可视化数据质量"""
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # 完整性图表
        completeness = report['completeness']
        ax1 = axes[0, 0]
        cols = list(completeness.keys())[:10]  # 只显示前10列
        values = [completeness[col] for col in cols]
        ax1.barh(cols, values, color='steelblue')
        ax1.set_xlabel('Completeness (%)')
        ax1.set_title('Data Completeness by Column (Top 10)')
        ax1.set_xlim(0, 100)
        
        # 一致性图表
        consistency = report['consistency']
        ax2 = axes[0, 1]
        if consistency:
            ax2.bar(consistency.keys(), consistency.values(), color='coral')
            ax2.set_ylabel('Consistency (%)')
            ax2.set_title('Data Consistency Metrics')
            ax2.set_ylim(0, 100)
            plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 概览
        ax3 = axes[1, 0]
        ax3.axis('off')
        summary_text = f"""
        Data Quality Summary
        
        Total Records: {report['total_records']}
        Total Columns: {report['total_columns']}
        
        Avg Completeness: {np.mean(list(completeness.values())):.1f}%
        Duplicate Rate: {report['duplicate_rate']:.2f}%
        """
        ax3.text(0.1, 0.5, summary_text, fontsize=12, family='monospace',
                verticalalignment='center')
        
        # 缺失值热图
        ax4 = axes[1, 1]
        ax4.axis('off')
        ax4.text(0.5, 0.5, 'Quality Visualization Complete', 
                ha='center', va='center', fontsize=14)
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        print(f"质量报告图表已保存: {output_path}")
        plt.close()


def main():
    """主函数"""
    print("="*60)
    print("数据采集与集成中的AI技术应用")
    print("方向4：数据清洗与集成")
    print("="*60)
    
    # 1. 加载数据
    print("\n[步骤 1] 加载数据...")
    clinical_df = pd.read_csv('./uploads/clinical_trials_report_Meningococcal_B_20251218_140152.csv')
    pubmed_df = pd.read_csv('./uploads/pubmed_literature_report_Meningococcal_B_20251218_140159.csv')
    vaccine_df = pd.read_csv('./uploads/vaccine_trials_20251218_140141.csv')
    
    print(f"✓ Clinical trials: {clinical_df.shape}")
    print(f"✓ PubMed literature: {pubmed_df.shape}")
    print(f"✓ Vaccine trials: {vaccine_df.shape}")
    
    # 2. 传统NLP数据清洗
    print("\n[步骤 2] 传统NLP数据清洗...")
    cleaner = DataCleaner()
    
    # 清洗临床试验数据
    clinical_cleaned = cleaner.clean_text_fields(
        clinical_df, 
        ['Title', 'Summary', 'Primary_Outcome']
    )
    clinical_cleaned = cleaner.standardize_dates(
        clinical_cleaned,
        ['Start_Date', 'Completion_Date']
    )
    clinical_cleaned = cleaner.standardize_age_columns(clinical_cleaned)
    
    # 标准化阶段
    clinical_cleaned['Phase'] = clinical_cleaned['Phase'].apply(cleaner.standardize_phase)
    
    # 处理缺失值
    clinical_cleaned = cleaner.handle_missing_values(
        clinical_cleaned,
        {
            'Phase': 'fill_unknown',
            'Collaborators': 'fill_na',
            'Countries': 'fill_na'
        }
    )
    
    # 清洗文献数据
    pubmed_cleaned = cleaner.clean_text_fields(
        pubmed_df,
        ['Title', 'Authors', 'Journal']
    )
    pubmed_cleaned = cleaner.standardize_dates(
        pubmed_cleaned,
        ['Publication_Date']
    )
    
    # 清洗疫苗数据
    vaccine_cleaned = cleaner.clean_text_fields(
        vaccine_df,
        ['Title', 'Brief_Summary', 'Vaccine_Name']
    )
    vaccine_cleaned = cleaner.standardize_dates(
        vaccine_cleaned,
        ['Start_Date', 'Completion_Date']
    )
    vaccine_cleaned = cleaner.standardize_age_columns(vaccine_cleaned)
    
    print(f"✓ 传统NLP清洗完成，记录了 {len(cleaner.cleaning_log)} 个操作")
    
    # 3. LLM增强清洗（可选）
    print("\n[步骤 3] LLM增强数据清洗...")
    print("注意: 如果未安装Ollama，将使用模拟模式")
    
    llm_cleaner = LLMEnhancedCleaner(use_real_llm=True)
    
    # 示例：提取疫苗名称
    print("提取疫苗名称示例...")
    sample_texts = clinical_cleaned['Summary'].head(3).tolist()
    for i, text in enumerate(sample_texts, 1):
        if pd.notna(text):
            vaccines = llm_cleaner.extract_vaccine_names(text)
            print(f"  样本 {i}: {vaccines}")
    
    # 4. 数据集成
    print("\n[步骤 4] 数据集成...")
    integrator = DataIntegrator()
    
    # 合并试验数据
    merged_trials = integrator.merge_trial_datasets(clinical_cleaned, vaccine_cleaned)
    
    # 创建统一模式
    unified_data = integrator.create_unified_schema(merged_trials)
    
    # 去重
    unified_data = integrator.deduplicate_records(unified_data)
    
    # 用文献数据丰富
    enriched_data = integrator.enrich_with_literature(unified_data, pubmed_cleaned)
    
    print(f"✓ 数据集成完成，最终数据集大小: {enriched_data.shape}")
    
    # 5. 数据质量分析
    print("\n[步骤 5] 数据质量分析...")
    qa = DataQualityAnalyzer()
    quality_report = qa.generate_quality_report(enriched_data)
    
    print("\n质量报告摘要:")
    print(f"  总记录数: {quality_report['total_records']}")
    print(f"  总列数: {quality_report['total_columns']}")
    print(f"  平均完整性: {np.mean(list(quality_report['completeness'].values())):.1f}%")
    print(f"  重复率: {quality_report['duplicate_rate']:.2f}%")
    
    # 生成可视化
    qa.visualize_quality(quality_report, './images/data_quality_report.png')
    
    # 6. 保存结果
    print("\n[步骤 6] 保存清洗后的数据...")
    
    # 保存统一的数据集
    enriched_data.to_csv('./results/cleaned_integrated_data.csv', index=False)
    print(f"✓ 统一数据集已保存: cleaned_integrated_data.csv")
    
    # 保存各个清洗后的数据集
    clinical_cleaned.to_csv('./results/clinical_trials_cleaned.csv', index=False)
    pubmed_cleaned.to_csv('./results/pubmed_literature_cleaned.csv', index=False)
    vaccine_cleaned.to_csv('./results/vaccine_trials_cleaned.csv', index=False)
    print(f"✓ 各数据集清洗版本已保存")
    
    # 保存质量报告
    with open('./results/quality_report.json', 'w', encoding='utf-8') as f:
        json.dump(quality_report, f, indent=2, default=str)
    print(f"✓ 质量报告已保存: quality_report.json")
    
    # 保存清洗日志
    logs = {
        'cleaning_operations': cleaner.cleaning_log,
        'integration_operations': integrator.integration_log
    }
    with open('./logs/processing_logs.json', 'w', encoding='utf-8') as f:
        json.dump(logs, f, indent=2, default=str)
    print(f"✓ 处理日志已保存: processing_logs.json")
    
    print("\n" + "="*60)
    print("数据清洗与集成流程完成！")
    print("="*60)
    
    return enriched_data, quality_report


if __name__ == "__main__":
    final_data, report = main()
