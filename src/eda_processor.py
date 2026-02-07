import pandas as pd
import numpy as np
import os
from datetime import datetime
from src.data_loader import load_data

class EDAProcessor:
    def __init__(self, df):
        self.df = df
        self._prepare_derived_columns()

    def _prepare_derived_columns(self):
        """
        EDA 분석을 위한 파생 변수 생성
        """
        # 1. 시간 기반 파생 변수
        self.df['order_year'] = self.df['주문일'].dt.year
        self.df['order_month'] = self.df['주문일'].dt.month
        
        # 시즌 정의
        def get_season(month):
            if month in [3, 4, 5]: return '봄'
            elif month in [6, 7, 8]: return '여름'
            elif month in [9, 10, 11]: return '가을'
            else: return '겨울'
        self.df['order_season'] = self.df['order_month'].apply(get_season)
        
        # 2. 고객 행태 기반 파생 변수
        self.df['is_repurchase'] = self.df['재구매 횟수'] > 0
        
        # 3. 상품 속성 기반 파생 변수
        # 가격대 그룹화 (기존 컬럼이 있으나 로직 확인용)
        bins = [0, 10000, 30000, 50000, 100000, np.inf]
        labels = ['1만원 이하', '1~3만원', '3~5만원', '5~10만원', '10만원 이상']
        self.df['price_group'] = pd.cut(self.df['실결제 금액'], bins=bins, labels=labels)

    def get_quality_check(self):
        """데이터 품질 점검 결과 요약"""
        missing_vals = self.df.isnull().sum()
        total_rows = len(self.df)
        return {
            "total_rows": total_rows,
            "missing_info": missing_vals[missing_vals > 0].to_dict(),
            "date_range": [self.df['주문일'].min(), self.df['주문일'].max()]
        }

    def analyze_sales_trend(self):
        """분석 1: 시계열 매출 및 취소 트렌드 교차표"""
        ct = pd.crosstab(self.df['order_month'], self.df['취소여부_bool'], 
                         values=self.df['실결제 금액'], aggfunc='sum').fillna(0)
        ct['취소율'] = (ct[True] / (ct[False] + ct[True]) * 100).round(2)
        return ct

    def analyze_repurchase_contribution(self):
        """분석 2: 재구매 여부별 기여도 교차표"""
        return self.df.groupby(['is_repurchase', 'order_season'])['실결제 금액'].agg(['sum', 'mean', 'count']).round(0)

    def analyze_regional_hotspots(self):
        """분석 3: 지역별-시즌별 매출 히트맵용 데이터"""
        return pd.pivot_table(self.df, values='실결제 금액', index='광역지역(정식)', 
                              columns='order_season', aggfunc='sum', fill_value=0)

    def generate_markdown_report(self, output_path):
        """최종 EDA 리포트 생성"""
        qc = self.get_quality_check()
        sales_ct = self.analyze_sales_trend()
        
        report = f"""# [EDA Report] 커머스 데이터 분석 결과 보고서
작성일: {datetime.now().strftime('%Y-%m-%d')}

## 1. 데이터 개요 및 품질
- **전체 주문 건수**: {qc['total_rows']:,} 건
- **분석 기간**: {qc['date_range'][0]} ~ {qc['date_range'][1]}
- **결측치 현황**: {qc['missing_info'] if qc['missing_info'] else '결측치 없음'}

## 2. 판매 트렌드 분석
| 월 | 실매출 합계 | 취소액 합계 | 취소율(%) |
|---|---:|---:|---:|
"""
        for month, row in sales_ct.iterrows():
            report += f"| {month}월 | {int(row[False]):,} | {int(row[True]):,} | {row['취소율']}% |\n"
            
        report += "\n## 3. 핵심 인사이트 요약\n"
        hotspots = self.analyze_regional_hotspots().sum(axis=1).sort_values(ascending=False).head(3)
        report += f"- **TOP 3 매출 지역**: {', '.join(hotspots.index.tolist())}\n"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        return output_path
