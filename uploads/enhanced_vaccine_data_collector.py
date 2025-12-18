"""
疫苗数据增强收集器
自动从多个公开数据源获取真实数据
"""

import requests
import pandas as pd
from datetime import datetime
import time
from bs4 import BeautifulSoup
import re
from typing import Dict, List

class EnhancedVaccineDataCollector:
    """增强版疫苗数据收集器 - 自动获取更多真实数据"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    # ==================== 1. ClinicalTrials.gov（增强版） ====================
    
    def get_clinical_trials_detailed(self, condition: str, max_results: int = 200) -> pd.DataFrame:
        """
        从ClinicalTrials.gov获取详细数据
        """
        print(f"\n【数据源1】ClinicalTrials.gov")
        print("-"*70)
        
        url = "https://clinicaltrials.gov/api/v2/studies"
        
        # 使用多个搜索策略
        search_strategies = [
            {"query.cond": condition, "query.intr": "vaccine"},
            {"query.term": f"{condition} vaccine"},
            {"query.cond": condition.split()[0]}  # 只用第一个词
        ]
        
        all_studies = []
        
        for i, params in enumerate(search_strategies, 1):
            params.update({
                "pageSize": 100,
                "format": "json",
                "countTotal": "true"
            })
            
            print(f"\n策略{i}: {params}")
            
            try:
                response = self.session.get(url, params=params, timeout=15)
                if response.status_code == 200:
                    data = response.json()
                    studies = data.get('studies', [])
                    print(f"  ✓ 找到 {data.get('totalCount', 0)} 项试验，获取 {len(studies)} 条")
                    
                    if studies:
                        all_studies.extend(studies)
                        
                        # 分页获取更多
                        page_token = data.get('nextPageToken')
                        page_count = 1
                        
                        while page_token and len(all_studies) < max_results:
                            params["pageToken"] = page_token
                            response = self.session.get(url, params=params, timeout=15)
                            if response.status_code == 200:
                                data = response.json()
                                new_studies = data.get('studies', [])
                                all_studies.extend(new_studies)
                                page_token = data.get('nextPageToken')
                                page_count += 1
                                print(f"  第{page_count}页: +{len(new_studies)} 条，共 {len(all_studies)} 条")
                                time.sleep(0.5)
                                if not new_studies:
                                    break
                            else:
                                break
                        
                        break  # 成功获取数据就停止尝试其他策略
                        
            except Exception as e:
                print(f"  ✗ 错误: {e}")
                continue
        
        if not all_studies:
            print("\n  ⚠ 未获取到数据")
            return pd.DataFrame()
        
        # 去重
        seen = set()
        unique_studies = []
        for study in all_studies:
            nct_id = study['protocolSection']['identificationModule']['nctId']
            if nct_id not in seen:
                seen.add(nct_id)
                unique_studies.append(study)
        
        print(f"\n  ✓ 去重后: {len(unique_studies)} 项唯一试验")
        
        # 提取详细信息
        detailed_data = []
        for study in unique_studies:
            protocol = study.get('protocolSection', {})
            
            identification = protocol.get('identificationModule', {})
            status = protocol.get('statusModule', {})
            design = protocol.get('designModule', {})
            arms = protocol.get('armsInterventionsModule', {})
            sponsor = protocol.get('sponsorCollaboratorsModule', {})
            contacts = protocol.get('contactsLocationsModule', {})
            outcomes = protocol.get('outcomesModule', {})
            eligibility = protocol.get('eligibilityModule', {})
            description = protocol.get('descriptionModule', {})
            
            # 提取干预措施
            interventions = arms.get('interventions', [])
            vaccine_names = [i.get('name', '') for i in interventions if 'vaccine' in i.get('type', '').lower()]
            
            # 提取国家
            locations = contacts.get('locations', [])
            countries = list(set([loc.get('country', '') for loc in locations]))
            
            detailed_data.append({
                'NCT_ID': identification.get('nctId', ''),
                'Title': identification.get('briefTitle', ''),
                'Status': status.get('overallStatus', ''),
                'Phase': ', '.join(design.get('phases', [])),
                'Start_Date': status.get('startDateStruct', {}).get('date', ''),
                'Completion_Date': status.get('completionDateStruct', {}).get('date', ''),
                'Enrollment': design.get('enrollmentInfo', {}).get('count', 0),
                'Study_Type': design.get('studyType', ''),
                'Allocation': design.get('designInfo', {}).get('allocation', ''),
                'Vaccine_Names': ' | '.join(vaccine_names),
                'Sponsor': sponsor.get('leadSponsor', {}).get('name', ''),
                'Collaborators': ', '.join([c.get('name', '') for c in sponsor.get('collaborators', [])]),
                'Countries': ', '.join(countries),
                'Primary_Outcome': outcomes.get('primaryOutcomes', [{}])[0].get('measure', '')[:200] if outcomes.get('primaryOutcomes') else '',
                'Min_Age': eligibility.get('minimumAge', ''),
                'Max_Age': eligibility.get('maximumAge', ''),
                'Sex': eligibility.get('sex', ''),
                'Summary': description.get('briefSummary', '')[:300],
                'URL': f"https://clinicaltrials.gov/study/{identification.get('nctId', '')}"
            })
        
        df = pd.DataFrame(detailed_data)
        print(f"  ✓ 提取了 {len(df)} 条详细记录")
        
        return df
    
    # ==================== 2. PubMed文献数据 ====================
    
    def get_pubmed_literature(self, search_term: str, max_results: int = 100) -> pd.DataFrame:
        """
        从PubMed获取相关文献
        """
        print(f"\n【数据源2】PubMed文献检索")
        print("-"*70)
        
        base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        
        # 第1步：搜索获取PMID列表
        search_url = f"{base_url}esearch.fcgi"
        search_params = {
            "db": "pubmed",
            "term": f"{search_term} vaccine clinical trial",
            "retmax": max_results,
            "retmode": "json",
            "sort": "relevance"
        }
        
        print(f"搜索: {search_term} vaccine clinical trial")
        
        try:
            response = self.session.get(search_url, params=search_params, timeout=15)
            response.raise_for_status()
            search_data = response.json()
            
            pmids = search_data.get('esearchresult', {}).get('idlist', [])
            total_count = search_data.get('esearchresult', {}).get('count', 0)
            
            print(f"  ✓ 找到 {total_count} 篇文献，获取前 {len(pmids)} 篇")
            
            if not pmids:
                print("  ⚠ 未找到相关文献")
                return pd.DataFrame()
            
            # 第2步：获取文献详情（分批处理）
            all_articles = []
            batch_size = 20
            
            for i in range(0, len(pmids), batch_size):
                batch_pmids = pmids[i:i+batch_size]
                
                fetch_url = f"{base_url}esummary.fcgi"
                fetch_params = {
                    "db": "pubmed",
                    "id": ",".join(batch_pmids),
                    "retmode": "json"
                }
                
                response = self.session.get(fetch_url, params=fetch_params, timeout=15)
                response.raise_for_status()
                fetch_data = response.json()
                
                results = fetch_data.get('result', {})
                
                for pmid in batch_pmids:
                    if pmid in results:
                        article = results[pmid]
                        
                        # 提取作者
                        authors = article.get('authors', [])
                        author_list = [a.get('name', '') for a in authors[:3]]  # 前3位作者
                        
                        all_articles.append({
                            'PMID': pmid,
                            'Title': article.get('title', ''),
                            'Authors': ', '.join(author_list) + (' et al.' if len(authors) > 3 else ''),
                            'Journal': article.get('fulljournalname', article.get('source', '')),
                            'Publication_Date': article.get('pubdate', ''),
                            'Volume': article.get('volume', ''),
                            'Issue': article.get('issue', ''),
                            'Pages': article.get('pages', ''),
                            'DOI': article.get('elocationid', '').replace('doi: ', ''),
                            'PubMed_URL': f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                        })
                
                print(f"  批次 {i//batch_size + 1}: +{len(batch_pmids)} 篇")
                time.sleep(0.5)  # 避免请求过快
            
            df = pd.DataFrame(all_articles)
            print(f"  ✓ 共获取 {len(df)} 篇文献详情")
            
            return df
            
        except Exception as e:
            print(f"  ✗ 错误: {e}")
            return pd.DataFrame()
    
    # ==================== 生成临床试验报告 ====================
    
    def generate_clinical_trials_report(self, condition: str, vaccine_type: str) -> tuple:
        """
        生成临床试验数据报告（单独Excel和CSV文件）
        """
        print("\n" + "="*70)
        print(f"        {vaccine_type} 疫苗临床试验数据收集")
        print("="*70)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        excel_file = f"clinical_trials_report_{vaccine_type}_{timestamp}.xlsx"
        csv_file = f"clinical_trials_report_{vaccine_type}_{timestamp}.csv"
        
        # 获取临床试验数据
        ct_data = self.get_clinical_trials_detailed(condition, max_results=2000)
        
        if not ct_data.empty:
            # 保存到Excel文件
            ct_data.to_excel(excel_file, index=False)
            print(f"\n✓ 临床试验Excel报告已生成: {excel_file}")
            
            # 保存到CSV文件
            ct_data.to_csv(csv_file, index=False, encoding='utf-8-sig')
            print(f"✓ 临床试验CSV报告已生成: {csv_file}")
            
            print(f"  • 共 {len(ct_data)} 项临床试验数据")
            return excel_file, csv_file
        else:
            print("\n⚠ 未生成临床试验报告，因为没有获取到数据")
            return "", ""
    
    # ==================== 生成PubMed文献报告 ====================
    
    def generate_pubmed_report(self, condition: str, vaccine_type: str) -> tuple:
        """
        生成PubMed文献报告（单独Excel和CSV文件）
        """
        print("\n" + "="*70)
        print(f"        {vaccine_type} 疫苗PubMed文献数据收集")
        print("="*70)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        excel_file = f"pubmed_literature_report_{vaccine_type}_{timestamp}.xlsx"
        csv_file = f"pubmed_literature_report_{vaccine_type}_{timestamp}.csv"
        
        # 获取PubMed文献数据
        pubmed_data = self.get_pubmed_literature(condition, max_results=1000)
        
        if not pubmed_data.empty:
            # 保存到Excel文件
            pubmed_data.to_excel(excel_file, index=False)
            print(f"\n✓ PubMed文献Excel报告已生成: {excel_file}")
            
            # 保存到CSV文件
            pubmed_data.to_csv(csv_file, index=False, encoding='utf-8-sig')
            print(f"✓ PubMed文献CSV报告已生成: {csv_file}")
            
            print(f"  • 共 {len(pubmed_data)} 篇文献数据")
            return excel_file, csv_file
        else:
            print("\n⚠ 未生成PubMed文献报告，因为没有获取到数据")
            return "", ""


# ==================== 主函数 ====================
def main():
    """主函数"""
    
    print("="*70)
    print("        疫苗数据增强收集器")
    print("        自动获取真实数据")
    print("="*70)
    
    collector = EnhancedVaccineDataCollector()
    
    # 收集B群脑膜炎疫苗数据
    condition = "meningococcal"
    vaccine_type = "Meningococcal_B"
    
    # 生成临床试验报告
    ct_excel, ct_csv = collector.generate_clinical_trials_report(condition, vaccine_type)
    
    # 生成PubMed文献报告
    pubmed_excel, pubmed_csv = collector.generate_pubmed_report(condition, vaccine_type)
    
    print("\n" + "="*70)
    print("✓ 数据收集完成！")
    print("="*70)
    
    if ct_excel:
        print(f"  • 临床试验Excel数据：{ct_excel}")
    if ct_csv:
        print(f"  • 临床试验CSV数据：{ct_csv}")
    if pubmed_excel:
        print(f"  • PubMed文献Excel数据：{pubmed_excel}")
    if pubmed_csv:
        print(f"  • PubMed文献CSV数据：{pubmed_csv}")


if __name__ == "__main__":
    main()