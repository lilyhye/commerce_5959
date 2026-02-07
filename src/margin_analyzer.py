import pandas as pd
import numpy as np

class MarginAnalyzer:
    def __init__(self, df):
        self.df = df.copy()
        self._calculate_margin_metrics()

    def _calculate_margin_metrics(self):
        """매출, 원가, 마진액, 마진율 산출 및 이상치 처리"""
        # 1. 기본 메트릭 산출
        # (판매단가 * 수량) - (공급단가 * 수량)
        # 수량은 '주문-취소 수량' 활용
        self.df['revenue'] = self.df['판매단가'] * self.df['주문-취소 수량']
        self.df['cost'] = self.df['공급단가'] * self.df['주문-취소 수량']
        self.df['margin_amount'] = self.df['revenue'] - self.df['cost']
        
        # 마진율 계산 (Revenue가 0인 경우 0으로 처리)
        self.df['margin_rate'] = (self.df['margin_amount'] / self.df['revenue'].replace(0, np.nan) * 100).fillna(0)
        
        # 2. 이상치 플래그 (마진율 < 0 또는 > 100)
        # ※ 100% 초과가 가능한 경우(원가가 0 등)가 있을 수 있으나, 일반적인 비즈니스 상식으로 플래깅
        self.df['is_negative_margin'] = self.df['margin_amount'] < 0
        self.df['is_abnormal_margin'] = (self.df['margin_rate'] < -100) | (self.df['margin_rate'] > 200)

    def get_margin_summary(self):
        """전체 마진율 요약 (평균, 중앙값)"""
        # 이상치 제외 데이터 기준 분석
        valid_df = self.df[~self.df['is_abnormal_margin']]
        
        return {
            "avg_margin_rate": round(valid_df['margin_rate'].mean(), 1),
            "median_margin_rate": round(valid_df['margin_rate'].median(), 1),
            "negative_margin_count": self.df['is_negative_margin'].sum(),
            "total_margin_amount": int(self.df['margin_amount'].sum())
        }

    def get_seller_margin_performance(self):
        """셀러별 매출 vs 마진율"""
        seller_stats = self.df.groupby('셀러명').agg({
            'revenue': 'sum',
            'margin_amount': 'sum'
        }).reset_index()
        
        seller_stats['margin_rate'] = (seller_stats['margin_amount'] / seller_stats['revenue'].replace(0, np.nan) * 100).fillna(0)
        return seller_stats.sort_values('revenue', ascending=False)

    def get_product_margin_performance(self, n=20):
        """판매량 TOP N 기준 상품별 마진율"""
        product_stats = self.df.groupby('상품명').agg({
            '주문-취소 수량': 'sum',
            'revenue': 'sum',
            'margin_amount': 'sum'
        }).reset_index()
        
        product_stats['margin_rate'] = (product_stats['margin_amount'] / product_stats['revenue'].replace(0, np.nan) * 100).fillna(0)
        return product_stats.sort_values('주문-취소 수량', ascending=False).head(n)

    def get_repurchase_margin_comparison(self):
        """재구매 vs 단일 주문 마진율 비교"""
        # phone_norm이 존재하는지 확인 (없으면 analytics나 repurchase_analyzer에서 로직 가져와야 함)
        if 'is_repurchaser' not in self.df.columns:
            # 임시로 재구매 횟수가 1회 이상인 주문건을 재구매 주문으로 간주하거나, 
            # 외부에서 마킹된 df를 받아온다고 가정 (app.py에서 처리됨)
            pass
            
        # 주문 기준 재구매 여부 (order_based_repurchase) 가 마킹되어 있다면 그것을 사용
        # 여기서는 df에 이미 마킹된 컬럼이 있다고 가정 (is_repurchase_order)
        group_col = 'is_repurchase_order' if 'is_repurchase_order' in self.df.columns else 'is_repurchaser'
        
        if group_col in self.df.columns:
            comp = self.df.groupby(group_col).agg({
                'margin_amount': 'sum',
                'revenue': 'sum'
            }).reset_index()
            comp['margin_rate'] = (comp['margin_amount'] / comp['revenue'].replace(0, np.nan) * 100).fillna(0)
            comp['type'] = comp[group_col].map({True: '재구매 주문', False: '단일 주문'})
            return comp
        return pd.DataFrame()

    def get_decision_matrix(self):
        """의사결정 매트릭스 분류"""
        # 상품별 판매량(Q), 마진율(M), 재구매율(RR) 교차
        # 여기서는 수량과 마진율 기준으로 분류
        prod_stats = self.get_product_margin_performance(n=100)
        
        q_median = prod_stats['주문-취소 수량'].median()
        m_median = prod_stats['margin_rate'].median()
        
        def classify(row):
            if row['주문-취소 수량'] >= q_median and row['margin_rate'] >= m_median:
                return '고판매·고마진 (브랜드 핵심)'
            elif row['주문-취소 수량'] >= q_median and row['margin_rate'] < m_median:
                return '고판매·저마진 (프로모션 재검토)'
            elif row['주문-취소 수량'] < q_median and row['margin_rate'] >= m_median:
                return '저판매·고마진 (노출 강화 후보)'
            else:
                return '저판매·저마진 (관리 대상)'
                
        prod_stats['segment'] = prod_stats.apply(classify, axis=1)
        return prod_stats
