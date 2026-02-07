import pandas as pd
import numpy as np
from datetime import datetime

class RFMSeasonAnalyzer:
    def __init__(self, df):
        self.df = df
        self._prepare_data()

    def _prepare_data(self):
        """시즌 정의 및 연락처 정규화"""
        self.df['주문일'] = pd.to_datetime(self.df['주문일'])
        self.df['month'] = self.df['주문일'].dt.month
        
        # 시즌 매핑
        def get_season(m):
            if m in [3, 4, 5]: return '봄'
            elif m in [6, 7, 8]: return '여름'
            elif m in [9, 10, 11]: return '가을'
            else: return '겨울'
        
        self.df['season'] = self.df['month'].apply(get_season)
        self.df['phone_norm'] = self.df['주문자연락처'].astype(str).str.replace(r'[^0-9]', '', regex=True)
        self.df['order_date_only'] = self.df['주문일'].dt.date

    def analyze_seasonal_products(self):
        """시즌별 인기 품종 분석"""
        seasonal_top = self.df.groupby(['season', '품종'])['실결제 금액'].sum().reset_index()
        # 시즌별 내림차순 정렬 후 상위 5개씩
        seasonal_top = seasonal_top.sort_values(['season', '실결제 금액'], ascending=[True, False])
        return seasonal_top.groupby('season').head(5)

    def calculate_rfm(self, base_date=None):
        """재구매 고객 대상 RFM 산출 및 등급 부여"""
        if base_date is None:
            base_date = self.df['주문일'].max()
        else:
            base_date = pd.to_datetime(base_date)

        # 고객별 집계 (최근 일자 기준)
        rfm = self.df.groupby('phone_norm').agg({
            '주문일': lambda x: (base_date - x.max()).days, # Recency
            'order_date_only': 'nunique',                  # Frequency (유니크 날짜수)
            '실결제 금액': 'sum'                             # Monetary
        }).reset_index()

        rfm.columns = ['phone_norm', 'recency', 'frequency', 'monetary']

        # 등급 부여 (설계안 기준 임계값 적용)
        def assign_grade(row):
            if row['recency'] <= 30 and row['frequency'] >= 5 and row['monetary'] >= 200000:
                return 'VIP'
            elif row['recency'] <= 60 and row['frequency'] >= 2:
                return 'Loyal'
            elif row['recency'] <= 90 and row['frequency'] == 1 and row['monetary'] >= 50000:
                return 'Potential'
            elif row['recency'] > 120 and row['frequency'] >= 2:
                return 'Slipping'
            elif row['recency'] > 180:
                return 'Lost'
            else:
                return 'General' # 기타 일반 고객

        rfm['grade'] = rfm.apply(assign_grade, axis=1)
        return rfm

    def get_rfm_scatter_data(self):
        """산점도용 RFM 데이터 반환"""
        return self.calculate_rfm()

    def get_grade_stats(self, rfm_df):
        """등급별 통계 요약"""
        stats = rfm_df.groupby('grade').agg({
            'phone_norm': 'count',
            'monetary': ['sum', 'mean']
        }).reset_index()
        stats.columns = ['grade', 'customer_count', 'total_revenue', 'avg_revenue']
        
        total_rev = stats['total_revenue'].sum()
        stats['revenue_share'] = (stats['total_revenue'] / total_rev * 100).round(1)
        return stats.sort_values('total_revenue', ascending=False)
