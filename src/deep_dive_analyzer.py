import pandas as pd
import numpy as np
from datetime import timedelta

class DeepDiveAnalyzer:
    def __init__(self, df):
        self.df = df.copy()
        # 데이터 전처리 (이벤트 여부, 날짜 등)
        self.df['주문일'] = pd.to_datetime(self.df['주문일'])
        # '이벤트 여부' 컬럼 사용 (Y/N)
        self.df['is_event'] = self.df['이벤트 여부'] == 'Y'
        # '선물세트_여부' 컬럼 사용
        self.df['is_gift'] = self.df['선물세트_여부'] == '선물용'

    # 1. 지역 x 셀러 영향력 분석
    def analyze_geo_seller(self):
        """지역별 top 셀러 매출 기여도 및 서울/경기 비교"""
        # 지역별 top 셀러 기여도
        geo_seller = self.df.groupby(['광역지역(정식)', '셀러명'])['실결제 금액'].sum().reset_index()
        geo_seller = geo_seller.sort_values(['광역지역(정식)', '실결제 금액'], ascending=[True, False])
        
        # 서울 vs 경기 상세 비교
        sk_df = self.df[self.df['광역지역(정식)'].isin(['서울특별시', '경기도'])]
        sk_comparison = sk_df.groupby('광역지역(정식)').agg({
            '실결제 금액': ['mean', 'median'],
            '무게(kg)': 'mean'
        }).reset_index()
        
        return geo_seller, sk_comparison

    # 2. 이벤트 효과 분석
    def analyze_event_effect(self):
        """이벤트 전/중/후 매출 & 순이익 변화"""
        # 이벤트 주문 발생 기간 추출
        event_data = self.df[self.df['is_event']]
        if event_data.empty:
            return pd.DataFrame()
            
        event_dates = event_data['주문일'].dt.date.unique()
        
        # 이벤트 중
        during_event = event_data
        
        # 이벤트 전/후 (예: 이벤트 시작 7일 전, 종료 7일 후)
        min_event = min(event_dates)
        max_event = max(event_dates)
        
        pre_event = self.df[(self.df['주문일'].dt.date < min_event) & 
                            (self.df['주문일'].dt.date >= min_event - timedelta(days=7))]
        post_event = self.df[(self.df['주문일'].dt.date > max_event) & 
                             (self.df['주문일'].dt.date <= max_event + timedelta(days=7))]
        
        stats = []
        for period, data in [('전', pre_event), ('중', during_event), ('후', post_event)]:
            if not data.empty:
                stats.append({
                    '기간': period,
                    '매출액': data['실결제 금액'].sum(),
                    '주문수': data['주문번호'].nunique(),
                    '평균마진율': ( (data['판매단가'] - data['공급단가']) / data['판매단가'].replace(0, np.nan) * 100).mean()
                })
        return pd.DataFrame(stats)

    # 3. 구매목적 기반 분석 (선물 vs 가정)
    def analyze_purchase_purpose(self):
        """선물용 vs 가정용 성과 비교"""
        # 상품성등급_그룹 컬럼 사용
        purpose_stats = self.df.groupby('is_gift').agg({
            '실결제 금액': 'mean',
            '판매단가': 'mean',
            '상품성등급_그룹': lambda x: pd.to_numeric(x, errors='coerce').mean()
        }).reset_index()
        purpose_stats['구분'] = purpose_stats['is_gift'].map({True: '선물용', False: '가정용'})
        return purpose_stats

    # 4. 셀러 로열티 & 재구매 구조
    def analyze_seller_loyalty(self):
        """셀러 단위 재구매 및 동일 셀러 vs 교차 셀러 분석"""
        # 고객별 구매 셀러 수
        customer_sellers = self.df.groupby('UID')['셀러명'].agg(['nunique', 'count']).reset_index()
        customer_sellers['is_repurchaser'] = customer_sellers['count'] >= 2
        
        # 동일 셀러 재구매: 특정 셀러에 2회 이상 주문한 고객이 있는가?
        rep_check = self.df.groupby(['UID', '셀러명'])['주문번호'].nunique().reset_index()
        same_seller_rep_uids = rep_check[rep_check['주문번호'] >= 2]['UID'].unique()
        
        # 결과 집계
        total_rep_customers = customer_sellers[customer_sellers['is_repurchaser']]
        same_seller_count = len(total_rep_customers[total_rep_customers['UID'].isin(same_seller_rep_uids)])
        cross_seller_count = len(total_rep_customers) - same_seller_count
        
        loyalty_split = pd.DataFrame({
            '구분': ['동일 셀러 재구매', '교차 셀러 재구매'],
            '고객수': [same_seller_count, cross_seller_count]
        })
        
        # 채널별 LTV (주문경로 사용)
        channel_ltv = self.df.groupby('주문경로').agg({
            '실결제 금액': 'sum',
            'UID': 'nunique'
        }).reset_index()
        channel_ltv.columns = ['판매채널', '매출합계', '고객수']
        channel_ltv['LTV'] = channel_ltv['매출합계'] / channel_ltv['고객수']
        
        return loyalty_split, channel_ltv

    # 5. 수익성 기준선 분석 및 시뮬레이션
    def get_profit_distribution(self):
        """순이익률 구간별 매출 분포"""
        df = self.df.copy()
        df['margin_rate'] = (df['판매단가'] - df['공급단가']) / df['판매단가'].replace(0, np.nan) * 100
        
        bins = [-np.inf, 0, 10, 20, 30, 50, np.inf]
        labels = ['역마진', '0-10%', '10-20%', '20-30%', '30-50%', '50% 이상']
        df['margin_bucket'] = pd.cut(df['margin_rate'], bins=bins, labels=labels)
        
        dist = df.groupby('margin_bucket')['실결제 금액'].sum().reset_index()
        dist['비중'] = dist['실결제 금액'] / dist['실결제 금액'].sum() * 100
        return dist

    def simulate_bep(self, margin_drop_pct):
        """마진율 하락 시 BEP 시뮬레이션"""
        current_rev = self.df['실결제 금액'].sum()
        current_cost = (self.df['공급단가'] * self.df['주문-취소 수량']).sum()
        current_profit = current_rev - current_cost
        
        # 마진율이 margin_drop_pct 만큼 하락할 때, 동일 이익을 유지하기 위한 매출 증대전략
        # New Profit = (Rev * (1 + Growth) * (Marg_Rate - Drop))
        # 여기서는 단순화하여 필요한 수량 증가율 제공
        avg_margin = (current_rev - current_cost) / current_rev if current_rev > 0 else 0
        new_margin = avg_margin - (margin_drop_pct / 100)
        
        if new_margin <= 0:
            return "수익 확보 불가능 (역마진)"
            
        required_growth = (avg_margin / new_margin) - 1
        return round(required_growth * 100, 1)
