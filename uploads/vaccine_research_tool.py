"""
疫苗研发数据收集工具 - 修复版
功能：从ClinicalTrials.gov收集疫苗研发相关数据
"""

import requests
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import json
import time

class VaccineResearchTool:
    """疫苗研发数据收集工具"""
    
    def __init__(self):
        self.ct_base_url = "https://clinicaltrials.gov/api/v2"
        self.session = requests.Session()
        
    def search_vaccine_trials(
        self,
        pathogen: str,
        vaccine_type: str = "vaccine",
        years: int = 5,
        max_results: int = 1000
    ) -> List[Dict]:
        """
        搜索疫苗临床试验
        
        Args:
            pathogen: 病原体名称（如 "meningococcal B" 或 "meningitis"）
            vaccine_type: 疫苗类型
            years: 回溯年数
            max_results: 最大结果数
        
        Returns:
            临床试验列表
        """
        print(f"\n正在搜索 {pathogen} 疫苗临床试验...")
        print("="*70)
        
        url = f"{self.ct_base_url}/studies"
        
        # 构建查询参数 - 简化版本
        params = {
            "query.cond": pathogen,
            "query.intr": vaccine_type,
            "pageSize": 100,
            "format": "json",
            "countTotal": "true"  # 注意这里改成字符串
        }
        
        print(f"请求URL: {url}")
        print(f"参数: {params}")
        print()
        
        all_studies = []
        page_token = None
        attempt = 0
        max_attempts = 3
        
        while len(all_studies) < max_results and attempt < max_attempts:
            if page_token:
                params["pageToken"] = page_token
            
            try:
                response = self.session.get(url, params=params, timeout=30)
                
                # 打印响应状态
                print(f"HTTP状态码: {response.status_code}")
                
                if response.status_code == 400:
                    print(f"错误响应: {response.text[:500]}")
                    
                    # 尝试简化搜索条件
                    if attempt == 0:
                        print("\n尝试简化搜索条件...")
                        # 只搜索疾病名称
                        params = {
                            "query.cond": pathogen.split()[0],  # 只取第一个词
                            "pageSize": 100,
                            "format": "json",
                            "countTotal": "true"
                        }
                        attempt += 1
                        continue
                    elif attempt == 1:
                        print("\n尝试更宽泛的搜索...")
                        # 更宽泛的搜索
                        params = {
                            "query.term": pathogen,
                            "pageSize": 100,
                            "format": "json",
                            "countTotal": "true"
                        }
                        attempt += 1
                        continue
                    else:
                        break
                
                response.raise_for_status()
                data = response.json()
                
                studies = data.get('studies', [])
                all_studies.extend(studies)
                
                total = data.get('totalCount', 0)
                print(f"已获取 {len(all_studies)} / {total} 条记录")
                
                page_token = data.get('nextPageToken')
                if not page_token or not studies:
                    break
                
                time.sleep(0.5)  # 避免请求过快
                
            except requests.exceptions.HTTPError as e:
                print(f"HTTP错误: {e}")
                attempt += 1
                if attempt >= max_attempts:
                    break
                print(f"重试 ({attempt}/{max_attempts})...")
                time.sleep(2)
                
            except Exception as e:
                print(f"其他错误: {e}")
                attempt += 1
                if attempt >= max_attempts:
                    break
                time.sleep(2)
        
        print(f"✓ 共获取 {len(all_studies)} 项临床试验\n")
        return all_studies
    
    def extract_vaccine_details(self, study: Dict) -> Dict:
        """提取疫苗详细信息"""
        protocol = study.get('protocolSection', {})
        
        # 基本信息
        identification = protocol.get('identificationModule', {})
        status = protocol.get('statusModule', {})
        description = protocol.get('descriptionModule', {})
        design = protocol.get('designModule', {})
        
        # 干预信息
        arms = protocol.get('armsInterventionsModule', {})
        interventions = arms.get('interventions', [])
        
        # 赞助商信息
        sponsor = protocol.get('sponsorCollaboratorsModule', {})
        
        # 地点信息
        contacts = protocol.get('contactsLocationsModule', {})
        locations = contacts.get('locations', [])
        
        # 结果信息
        outcomes = protocol.get('outcomesModule', {})
        
        # 资格标准
        eligibility = protocol.get('eligibilityModule', {})
        
        # 提取疫苗信息
        vaccine_info = []
        for intervention in interventions:
            vaccine_info.append({
                'name': intervention.get('name', 'N/A'),
                'type': intervention.get('type', 'N/A'),
                'description': intervention.get('description', 'N/A')[:200]
            })
        
        # 提取国家
        countries = list(set([loc.get('country', 'N/A') for loc in locations]))
        
        return {
            # 基本信息
            'NCT_ID': identification.get('nctId', 'N/A'),
            'Title': identification.get('briefTitle', 'N/A'),
            'Official_Title': identification.get('officialTitle', 'N/A'),
            'Overall_Status': status.get('overallStatus', 'N/A'),
            'Phase': ', '.join(design.get('phases', ['N/A'])),
            
            # 时间信息
            'Start_Date': status.get('startDateStruct', {}).get('date', 'N/A'),
            'Primary_Completion_Date': status.get('primaryCompletionDateStruct', {}).get('date', 'N/A'),
            'Completion_Date': status.get('completionDateStruct', {}).get('date', 'N/A'),
            'Last_Update': status.get('lastUpdatePostDateStruct', {}).get('date', 'N/A'),
            
            # 设计信息
            'Study_Type': design.get('studyType', 'N/A'),
            'Enrollment': design.get('enrollmentInfo', {}).get('count', 'N/A'),
            'Allocation': design.get('designInfo', {}).get('allocation', 'N/A'),
            'Intervention_Model': design.get('designInfo', {}).get('interventionModel', 'N/A'),
            'Masking': design.get('designInfo', {}).get('maskingInfo', {}).get('masking', 'N/A'),
            
            # 疫苗信息
            'Vaccine_Name': vaccine_info[0]['name'] if vaccine_info else 'N/A',
            'Vaccine_Type': vaccine_info[0]['type'] if vaccine_info else 'N/A',
            'Vaccine_Description': vaccine_info[0]['description'] if vaccine_info else 'N/A',
            'All_Interventions': ' | '.join([i['name'] for i in interventions]),
            
            # 赞助商
            'Lead_Sponsor': sponsor.get('leadSponsor', {}).get('name', 'N/A'),
            'Collaborators': ', '.join([c.get('name', '') for c in sponsor.get('collaborators', [])]),
            
            # 地点
            'Countries': ', '.join(countries),
            'Num_Locations': len(locations),
            
            # 结果指标
            'Primary_Outcome': outcomes.get('primaryOutcomes', [{}])[0].get('measure', 'N/A') if outcomes.get('primaryOutcomes') else 'N/A',
            'Secondary_Outcomes_Count': len(outcomes.get('secondaryOutcomes', [])),
            
            # 资格标准
            'Min_Age': eligibility.get('minimumAge', 'N/A'),
            'Max_Age': eligibility.get('maximumAge', 'N/A'),
            'Sex': eligibility.get('sex', 'N/A'),
            'Healthy_Volunteers': eligibility.get('healthyVolunteers', 'N/A'),
            
            # 摘要
            'Brief_Summary': description.get('briefSummary', 'N/A')[:500],
            
            # 链接
            'ClinicalTrials_URL': f"https://clinicaltrials.gov/study/{identification.get('nctId', '')}"
        }
    
    def analyze_trials(self, studies: List[Dict]) -> pd.DataFrame:
        """分析临床试验数据并生成统计报告"""
        if not studies:
            return pd.DataFrame()
        
        # 提取所有试验的详细信息
        print("正在提取详细信息...")
        detailed_data = [self.extract_vaccine_details(study) for study in studies]
        df = pd.DataFrame(detailed_data)
        
        print("\n数据统计分析：")
        print("="*70)
        print(f"总试验数：{len(df)}")
        print(f"\n按阶段分布：")
        print(df['Phase'].value_counts())
        print(f"\n按状态分布：")
        print(df['Overall_Status'].value_counts())
        print(f"\n主要赞助商（前10）：")
        print(df['Lead_Sponsor'].value_counts().head(10))
        
        return df
    
    def export_to_csv(self, df: pd.DataFrame, filename: str):
        """导出为CSV文件"""
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"\n✓ 数据已导出到: {filename}")
        print(f"  - 总行数: {len(df)}")
        print(f"  - 总列数: {len(df.columns)}")
    
    def export_to_excel(self, df: pd.DataFrame, filename: str):
        """导出为Excel文件（多个工作表）"""
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # 主数据表
            df.to_excel(writer, sheet_name='All Trials', index=False)
            
            # 按阶段分组
            if 'Phase' in df.columns:
                phase_summary = df.groupby('Phase').size().reset_index(name='Count')
                phase_summary.to_excel(writer, sheet_name='By Phase', index=False)
            
            # 按状态分组
            if 'Overall_Status' in df.columns:
                status_summary = df.groupby('Overall_Status').size().reset_index(name='Count')
                status_summary.to_excel(writer, sheet_name='By Status', index=False)
            
            # 按赞助商分组
            if 'Lead_Sponsor' in df.columns:
                sponsor_summary = df['Lead_Sponsor'].value_counts().reset_index()
                sponsor_summary.columns = ['Sponsor', 'Count']
                sponsor_summary.to_excel(writer, sheet_name='By Sponsor', index=False)
        
        print(f"✓ 数据已导出到: {filename}")


# ==================== 测试函数 ====================
def test_api_connection():
    """测试API连接"""
    print("\n【API连接测试】")
    print("-"*70)
    
    # 测试1：简单查询
    print("\n测试1：简单查询（COVID-19疫苗）")
    url = "https://clinicaltrials.gov/api/v2/studies"
    params = {
        "query.cond": "COVID-19",
        "query.intr": "vaccine",
        "pageSize": 5,
        "format": "json"
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 成功！找到 {data.get('totalCount', 0)} 项试验")
            print(f"  返回 {len(data.get('studies', []))} 条记录")
        else:
            print(f"✗ 失败: {response.text[:200]}")
    except Exception as e:
        print(f"✗ 错误: {e}")
    
    # 测试2：脑膜炎查询（简化版）
    print("\n测试2：脑膜炎疫苗查询")
    params = {
        "query.cond": "meningitis",
        "query.intr": "vaccine",
        "pageSize": 5,
        "format": "json"
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 成功！找到 {data.get('totalCount', 0)} 项试验")
            print(f"  返回 {len(data.get('studies', []))} 条记录")
        else:
            print(f"✗ 失败: {response.text[:200]}")
    except Exception as e:
        print(f"✗ 错误: {e}")
    
    # 测试3：脑膜炎球菌B查询
    print("\n测试3：脑膜炎球菌B疫苗查询")
    params = {
        "query.cond": "meningococcal",
        "pageSize": 5,
        "format": "json"
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 成功！找到 {data.get('totalCount', 0)} 项试验")
            print(f"  返回 {len(data.get('studies', []))} 条记录")
            
            # 显示前3个试验标题
            if data.get('studies'):
                print("\n  前3项试验：")
                for i, study in enumerate(data['studies'][:3], 1):
                    title = study['protocolSection']['identificationModule']['briefTitle']
                    nct = study['protocolSection']['identificationModule']['nctId']
                    print(f"    {i}. {nct}: {title[:80]}...")
        else:
            print(f"✗ 失败: {response.text[:200]}")
    except Exception as e:
        print(f"✗ 错误: {e}")


# ==================== 主函数 ====================
def main():
    """主函数"""
    
    print("="*70)
    print("        疫苗研发数据收集工具 - 修复版")
    print("        Vaccine Research Data Collection Tool")
    print("="*70)
    
    # 先测试API连接
    test_api_connection()
    
    print("\n" + "="*70)
    input("按Enter键继续数据收集...")
    print()
    
    # 创建工具实例
    tool = VaccineResearchTool()
    
    # 搜索临床试验 - 使用多个搜索词尝试
    print("\n第1步：搜索临床试验数据")
    print("-"*70)
    
    search_terms = [
        "meningococcal B",
        "meningococcal serogroup B", 
        "Neisseria meningitidis B",
        "meningitis B"
    ]
    
    all_studies = []
    for term in search_terms:
        print(f"\n尝试搜索词: {term}")
        studies = tool.search_vaccine_trials(
            pathogen=term,
            vaccine_type="vaccine",
            years=10,
            max_results=1000
        )
        
        if studies:
            all_studies.extend(studies)
            print(f"✓ 找到 {len(studies)} 项试验")
            break  # 找到结果就停止
        else:
            print(f"✗ 未找到结果，尝试下一个搜索词...")
    
    # 去重
    if all_studies:
        # 根据NCT ID去重
        seen_ncts = set()
        unique_studies = []
        for study in all_studies:
            nct_id = study['protocolSection']['identificationModule']['nctId']
            if nct_id not in seen_ncts:
                seen_ncts.add(nct_id)
                unique_studies.append(study)
        
        all_studies = unique_studies
        print(f"\n去重后共 {len(all_studies)} 项唯一试验")
    
    if not all_studies:
        print("\n未找到相关临床试验")
        print("\n建议：")
        print("1. 使用更通用的搜索词（如 'meningococcal' 或 'meningitis'）")
        print("2. 访问 https://clinicaltrials.gov 手动搜索确认数据存在")
        print("3. 检查网络连接")
        return
    
    # 分析数据
    print("\n第2步：分析临床试验数据")
    print("-"*70)
    df = tool.analyze_trials(all_studies)
    
    # 导出数据
    print("\n第3步：导出数据")
    print("-"*70)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    csv_filename = f"vaccine_trials_{timestamp}.csv"
    tool.export_to_csv(df, csv_filename)
    
    excel_filename = f"vaccine_trials_{timestamp}.xlsx"
    tool.export_to_excel(df, excel_filename)
    
    print("\n" + "="*70)
    print("数据收集完成！")
    print("="*70)
    print(f"\n生成的文件：")
    print(f"  1. {csv_filename}")
    print(f"  2. {excel_filename}")
    print(f"\n可以用Excel或Pandas打开这些文件进行进一步分析")


if __name__ == "__main__":
    main()