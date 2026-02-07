import pandas as pd
import numpy as np

class RepurchaseAnalyzer:
    def __init__(self, df):
        self.df = df
        self._prepare_customer_data()

    def _prepare_customer_data(self):
        """연락처 기반 정규화 및 고객별 주문 일자 집계"""
        # 1. 연락처 정규화 (숫자만 남기기)
        self.df['phone_norm'] = self.df['주문자연락처'].astype(str).str.replace(r'[^0-9]', '', regex=True)
        
        # 2. 날짜만 추출
        self.df['order_date_only'] = pd.to_datetime(self.df['주문일']).dt.date
        
        # 3. 고객별 유니크 주문 일자 정보 생성
        self.customer_activity = self.df.groupby('phone_norm').agg(
            unique_days=('order_date_only', 'nunique'),
            first_order=('order_date_only', 'min'),
            last_order=('order_date_only', 'max'),
            total_revenue=('실결제 금액', 'sum'),
            total_orders=('주문번호', 'count')
        ).reset_index()
        
        # 4. 재구매자 판별 (유니크 날짜 2개 이상)
        self.customer_activity['is_repurchaser'] = self.customer_activity['unique_days'] >= 2
        
        # 5. 원본 데이터에 재구매 여부 맵핑
        rep_phones = self.customer_activity[self.customer_activity['is_repurchaser']]['phone_norm']
        self.df['is_repurchaser'] = self.df['phone_norm'].isin(rep_phones)

    def get_comparison_summary(self):
        """단일 구매 vs 재구매 고객 성과 비교표"""
        summary = self.customer_activity.groupby('is_repurchaser').agg(
            customer_count=('phone_norm', 'count'),
            avg_ltv=('total_revenue', 'mean'),
            total_revenue_sum=('total_revenue', 'sum')
        ).reset_index()
        
        summary['customer_type'] = summary['is_repurchaser'].map({True: '재구매 고객', False: '단일 구매 고객'})
        total_rev = summary['total_revenue_sum'].sum()
        summary['revenue_share'] = (summary['total_revenue_sum'] / total_rev * 100).round(1)
        
        return summary

    def analyze_purchase_cycle(self):
        """재구매 고객의 평균 구매 주기 분석"""
        repurchasers = self.customer_activity[self.customer_activity['is_repurchaser']].copy()
        
        if len(repurchasers) == 0:
            return {"mean_cycle": 0, "median_cycle": 0}
            
        repurchasers['cycle_days'] = (pd.to_datetime(repurchasers['last_order']) - 
                                      pd.to_datetime(repurchasers['first_order'])).dt.days
        repurchasers['avg_cycle'] = repurchasers['cycle_days'] / (repurchasers['unique_days'] - 1)
        
        return {
            "mean_cycle": round(repurchasers['avg_cycle'].mean(), 1),
            "median_cycle": round(repurchasers['avg_cycle'].median(), 1)
        }

    def analyze_item_flow(self):
        """재구매 고객의 첫 구매 및 재구매 품종 패턴"""
        rep_df = self.df[self.df['is_repurchaser']].sort_values(['phone_norm', '주문일'])
        
        # 첫 구매 상품 (최초 주문일의 상품들)
        first_dates = rep_df.groupby('phone_norm')['order_date_only'].transform('min')
        first_items = rep_df[rep_df['order_date_only'] == first_dates]['품종']
        
        # 재구매 상품 (최초 주문일 이후의 상품들)
        later_items = rep_df[rep_df['order_date_only'] > first_dates]['품종']
        
        return {
            "initial_top": first_items.value_counts().head(5),
            "repurchase_top": later_items.value_counts().head(5)
        }

    def get_daily_sales_order(self):
        """
        일별 매출 및 주문 건수 트렌드 데이터
        """
        daily_data = self.df.groupby(self.df['주문일'].dt.date).agg({
            '실결제 금액': 'sum',
            '주문번호': 'nunique'
        }).reset_index()
        daily_data.columns = ['date', 'revenue', 'order_count']
        return daily_data

    def get_order_based_repurchase_metrics(self):
        """요구사항에 맞춘 주문 기준 재구매 지표 산출"""
        # 1. 고객별 최초 주문일 산출
        first_order_dates = self.df.groupby('phone_norm')['order_date_only'].min().reset_index()
        first_order_dates.columns = ['phone_norm', 'first_order_date']
        
        # 2. 원본 데이터에 최초 주문일 결합
        df_merged = pd.merge(self.df, first_order_dates, on='phone_norm')
        
        # 3. 재구매 주문 판별: (주문일 > 최초 주문일)
        # ※ 동일 날짜 내 다중 주문은 재구매로 보지 않음 (주문일이 달라야 함)
        df_merged['is_repurchase_order'] = df_merged['order_date_only'] > df_merged['first_order_date']
        
        # 4. 주문 건수 집계 (Distinct 주문번호 기준)
        total_unique_orders = df_merged['주문번호'].nunique()
        repurchase_unique_orders = df_merged[df_merged['is_repurchase_order']]['주문번호'].nunique()
        
        order_based_rr = round(repurchase_unique_orders / total_unique_orders * 100, 2) if total_unique_orders > 0 else 0
        
        return {
            "total_orders": total_unique_orders,
            "repurchase_orders": repurchase_unique_orders,
            "repurchase_rate": order_based_rr
        }

    def get_repurchase_metrics_summary(self):
        """재구매 행동 지표 요약"""
        repurchasers = self.customer_activity[self.customer_activity['is_repurchaser']]
        if len(repurchasers) == 0:
            return {"total_repurchasers": 0, "avg_orders": 0, "max_orders": 0, "avg_cycle": 0}
        
        cycle_info = self.analyze_purchase_cycle()
        return {
            "total_repurchasers": len(repurchasers),
            "avg_orders": round(repurchasers['unique_days'].mean(), 1),
            "max_orders": repurchasers['unique_days'].max(),
            "avg_cycle": cycle_info['mean_cycle']
        }

    def get_order_count_dist(self):
        """고객별 총 주문 횟수(방문 일수) 비중"""
        dist = self.customer_activity.groupby('unique_days').size().reset_index(name='count')
        total = dist['count'].sum()
        dist['share'] = (dist['count'] / total * 100).round(1)
        return dist

    def get_repurchase_interval_data(self):
        """재구매 고객의 방문 간격 데이터 (Days)"""
        rep_phones = self.customer_activity[self.customer_activity['is_repurchaser']]['phone_norm']
        rep_df = self.df[self.df['phone_norm'].isin(rep_phones)].sort_values(['phone_norm', '주문일'])
        
        # 고객별/날짜별 유니크 시점 추출
        unique_sessions = rep_df[['phone_norm', 'order_date_only']].drop_duplicates()
        unique_sessions['prev_order_date'] = unique_sessions.groupby('phone_norm')['order_date_only'].shift(1)
        
        # 간격 계산
        unique_sessions['interval'] = (pd.to_datetime(unique_sessions['order_date_only']) - 
                                       pd.to_datetime(unique_sessions['prev_order_date'])).dt.days
        
        return unique_sessions['interval'].dropna()

    def analyze_by_dimension(self, dimension_col):
        """특정 차원(품종, 셀러, 회원구분 등)별 재구매율 산출 (고객 기준)"""
        # 고객별 재구매 여부 데이터프레임
        customer_status = self.customer_activity[['phone_norm', 'is_repurchaser']]
        
        # 차원 컬럼과 연락처 매핑 (한 고객이 여러 품목을 살 수 있으므로)
        dim_customer = self.df[[dimension_col, 'phone_norm']].drop_duplicates()
        
        # 재구매 여부 조인
        merged = pd.merge(dim_customer, customer_status, on='phone_norm')
        
        # 차원별 통계
        result = merged.groupby(dimension_col).agg(
            total_customers=('phone_norm', 'count'),
            repurchase_customers=('is_repurchaser', 'sum')
        ).reset_index()
        
        result['repurchase_rate'] = (result['repurchase_customers'] / result['total_customers'] * 100).round(1)
        return result.sort_values('repurchase_rate', ascending=False)

    def analyze_order_repurchase_by_dimension(self, dim_col):
        """
        차원(dim_col)별 주문 기준 재구매율 산출
        - UID 기준으로 주문 순서 계산
        - 2번째 주문부터 재구매로 정의
        - 전체 주문 수 대비 재구매 주문 비율 계산
        """
        # 1. UID별 주문 시간 기준 순서 계산 (주문번호 기준 유니크 주문 추출 우선)
        # 같은 주문번호 내 여러 품목이 있을 수 있으므로 주문번호 단위로 순서를 매겨야 함
        order_sequence = self.df.sort_values(['UID', '주문일']).groupby(['UID', '주문번호']).head(1).copy()
        order_sequence['order_rank'] = order_sequence.groupby('UID').cumcount() + 1
        
        # 2. 재구매 주문 여부 플래그 생성 (2회차 이상)
        repurchase_order_ids = order_sequence[order_sequence['order_rank'] >= 2]['주문번호'].unique()
        
        # 3. 원본 데이터에 재구매 주문 여부 매핑
        # 주의: 한 주문번호는 동일한 dim_col 값을 가진다고 가정하거나, 주문번호-dim_col 쌍으로 분석해야 함
        # 여기서는 주문번호 단위로 분석을 진행함
        df_orders = self.df.groupby([dim_col, '주문번호']).size().reset_index().rename(columns={0: '_count'})
        df_orders['is_repurchase_order'] = df_orders['주문번호'].isin(repurchase_order_ids)
        
        # 4. 차원별 통계 산출
        result = df_orders.groupby(dim_col).agg(
            total_orders=('주문번호', 'count'),
            repurchase_orders=('is_repurchase_order', 'sum')
        ).reset_index()
        
        # 5. 재구매율 계산 및 정렬
        result['repurchase_rate'] = (result['repurchase_orders'] / result['total_orders'] * 100).round(1)
        return result.sort_values('repurchase_rate', ascending=False)
