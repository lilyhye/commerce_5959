import pandas as pd
import numpy as np
import re
from collections import Counter

class SellerAnalyzer:
    def __init__(self, df):
        self.df = df

    def get_top_30_sellers(self):
        """판매량(Net Quantity) 기준 Top 30 셀러 추출"""
        # 실 판매 수량 계산
        seller_performance = self.df.groupby('셀러명')['주문-취소 수량'].sum().sort_values(ascending=False)
        return seller_performance.head(30).reset_index(name='net_quantity')

    def extract_keywords(self, text):
        """텍스트에서 핵심 키워드 토큰 분리 (정규식 기반 간이 토큰화)"""
        if not isinstance(text, str): return []
        
        # 특수문자 제거 및 공백 기준 분리
        # 분석에 방해되는 단순 수치나 기호 제거
        clean_text = re.sub(r'\[|\]|\(|\)|\,|\+|\d+|\.', ' ', text)
        tokens = [t.strip() for t in clean_text.split() if len(t.strip()) > 1]
        
        # 불용어 처리 (예시)
        stop_words = ['출고', '예정', '포함', '사이즈', '무게', '상자', '이벤트']
        return [t for t in tokens if t not in stop_words]

    def analyze_seller_keywords(self, top_n=30):
        """상위 셀러들의 상품명 기반 키워드 영향력 분석"""
        top_sellers_list = self.get_top_30_sellers()['셀러명'].tolist()
        top_df = self.df[self.df['셀러명'].isin(top_sellers_list)]
        
        keyword_impact = Counter()
        
        for _, row in top_df.iterrows():
            keywords = self.extract_keywords(row['상품명'])
            weight = row['주문-취소 수량'] # 판매량을 가중치로 사용
            
            for k in keywords:
                keyword_impact[k] += weight
                
        # 결과 데이터프레임 변환
        result = pd.DataFrame(keyword_impact.most_common(20), columns=['keyword', 'impact_score'])
        return result

    def get_seller_stats_table(self):
        """셀러별 성과 및 주력 상품 키워드 요약표 생성"""
        top_30 = self.get_top_30_sellers()
        
        # 각 셀러별 최다 판매 상품명 키워드 하나씩 추출
        top_30['main_keyword'] = top_30['셀러명'].apply(
            lambda x: Counter(
                [k for text in self.df[self.df['셀러명']==x]['상품명'] for k in self.extract_keywords(text)]
            ).most_common(1)[0][0] if len(self.df[self.df['셀러명']==x]) > 0 else 'N/A'
        )
        
        return top_30

    def get_rfm_scatter_data(self):
        """산점도용 RFM 데이터 (로그 변환 등 전처리 포함 가능)"""
        # Assuming self.calculate_rfm() exists or needs to be implemented elsewhere
        # For now, returning a placeholder or an error if not defined.
        # If self.calculate_rfm() is meant to be part of this class, it should be added.
        # As per the instruction, this method should return RFM data for scatter plot.
        # The provided snippet `rfm['grade'] = rfm.apply(assign_grade, axis=1)`
        # suggests an RFM dataframe `rfm` is expected.
        # This implementation assumes `self.calculate_rfm()` is a method that returns the RFM dataframe.
        if hasattr(self, 'calculate_rfm') and callable(getattr(self, 'calculate_rfm')):
            rfm = self.calculate_rfm()
            # Example of adding a grade, assuming assign_grade is defined globally or as a static method
            # if 'assign_grade' in globals() and callable(globals()['assign_grade']):
            #     rfm['grade'] = rfm.apply(assign_grade, axis=1)
            return rfm
        else:
            # Placeholder or error if calculate_rfm is not defined
            raise NotImplementedError("calculate_rfm method is not implemented in SellerAnalyzer.")

    def analyze_sales_trend(self):
        """최근 주간(WoW) 판매량 급증/급감 셀러 분석"""
        max_date = self.df['주문일'].max()
        recent_end = max_date
        recent_start = recent_end - pd.Timedelta(days=6)
        prev_end = recent_start - pd.Timedelta(days=1)
        prev_start = prev_end - pd.Timedelta(days=6)

        recent_df = self.df[(self.df['주문일'] >= recent_start) & (self.df['주문일'] <= recent_end)]
        prev_df = self.df[(self.df['주문일'] >= prev_start) & (self.df['주문일'] <= prev_end)]

        recent_sales = recent_df.groupby('셀러명')['주문-취소 수량'].sum().reset_index(name='recent_sales')
        prev_sales = prev_df.groupby('셀러명')['주문-취소 수량'].sum().reset_index(name='prev_sales')

        trend_df = pd.merge(recent_sales, prev_sales, on='셀러명', how='outer').fillna(0)

        # 최소 모수 필터 (디렉티브 반영: 이전 5건 이상 또는 최근 10건 이상)
        trend_df = trend_df[(trend_df['prev_sales'] >= 5) | (trend_df['recent_sales'] >= 10)]

        trend_df['growth_rate'] = ((trend_df['recent_sales'] - trend_df['prev_sales']) / 
                                    trend_df['prev_sales'].replace(0, np.nan) * 100).fillna(100.0)
        
        # 무한대 처리
        trend_df['growth_rate'] = trend_df['growth_rate'].apply(lambda x: 100.0 if x == float('inf') else x)

        surge = trend_df[trend_df['growth_rate'] >= 30].sort_values('growth_rate', ascending=False).head(10)
        drop = trend_df[trend_df['growth_rate'] <= -30].sort_values('growth_rate', ascending=True).head(10)

        return surge, drop

    def analyze_seller_lifecycle(self):
        """월별 셀러 활동 지표 (활동/신규/이탈)"""
        self.df['month_yr'] = self.df['주문일'].dt.to_period('M')
        monthly_seller = self.df.groupby('month_yr')['셀러명'].unique().to_dict()
        
        months = sorted(monthly_seller.keys())
        lifecycle_stats = []
        
        all_time_sellers = set()
        
        for i, m in enumerate(months):
            current_sellers = set(monthly_seller[m])
            new_sellers = current_sellers - all_time_sellers
            
            # 이탈 셀러 (이전 달에는 있었으나 이번 달에 없는 경우 - 단순 정의)
            churned_sellers = set()
            if i > 0:
                prev_sellers = set(monthly_seller[months[i-1]])
                churned_sellers = prev_sellers - current_sellers
            
            prev_count = len(monthly_seller[months[i-1]]) if i > 0 else len(current_sellers)
            
            stats = {
                'month': str(m),
                'active_count': len(current_sellers),
                'new_count': len(new_sellers),
                'churn_count': len(churned_sellers),
                'inflow_rate': round(len(new_sellers) / prev_count * 100, 1) if i > 0 else 100.0,
                'churn_rate': round(len(churned_sellers) / prev_count * 100, 1) if i > 0 else 0.0
            }
            lifecycle_stats.append(stats)
            all_time_sellers.update(current_sellers)
            
        return pd.DataFrame(lifecycle_stats)

    def get_keyword_heatmap_matrix(self):
        """상위 30위 셀러의 키워드 활용 패턴 히트맵용 매트릭스"""
        top_sellers = self.get_top_30_sellers()['셀러명'].tolist()
        top_df = self.df[self.df['셀러명'].isin(top_sellers)].copy()
        
        # 키워드 추출 및 데이터 확장
        rows = []
        for _, row in top_df.iterrows():
            keywords = self.extract_keywords(row['상품명'])
            for kw in keywords:
                rows.append({'셀러명': row['셀러명'], 'keyword': kw, 'sales': row['실결제 금액']})
        
        kw_df = pd.DataFrame(rows)
        if kw_df.empty: return pd.DataFrame()
        
        # 상위 20개 빈도 키워드 선정
        top_keywords = kw_df['keyword'].value_counts().head(20).index.tolist()
        kw_df = kw_df[kw_df['keyword'].isin(top_keywords)]
        
        # Pivot 테이블 생성
        heatmap_df = kw_df.pivot_table(index='셀러명', columns='keyword', values='sales', aggfunc='sum').fillna(0)
        
        # 가독성을 위해 로그 스케일 또는 정규화 (선택적)
        return heatmap_df
