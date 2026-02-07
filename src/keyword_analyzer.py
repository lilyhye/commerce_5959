import pandas as pd
import re

class KeywordRevenueAnalyzer:
    def __init__(self, df):
        self.df = df
        self.keyword_groups = {
            '이벤트': ['1\+1', '사전예약'],
            '맛 강조': ['과즙폭발', '꿀', '당도'],
            '가성비': ['실속'],
            '품종': ['타이벡', '조생'],
            '원산지': ['제주', '해남']
        }
        self._tag_data()

    def tag_keywords(self):
        """태깅된 데이터프레임 반환 (대시보드 호환용)"""
        return self.df

    def _tag_data(self):
        """상품명 및 옵션을 기반으로 키워드 그룹 태깅"""
        # 분석 대상 텍스트 결합 (상품명 + 옵션)
        self.df['combined_text'] = self.df['상품명'].fillna('') + ' ' + self.df['고객선택옵션'].fillna('')
        
        for group, keywords in self.keyword_groups.items():
            pattern = '|'.join(keywords)
            # 대소문자 무시 매칭 (re.IGNORECASE)
            self.df[f'tag_{group}'] = self.df['combined_text'].apply(
                lambda x: bool(re.search(pattern, str(x), re.IGNORECASE))
            )

    def analyze_monthly_contribution(self):
        """월별 키워드 그룹별 매출 기여도 산출"""
        self.df['order_month'] = pd.to_datetime(self.df['주문일']).dt.month
        
        months = sorted(self.df['order_month'].unique())
        monthly_stats = []

        for month in months:
            m_df = self.df[self.df['order_month'] == month]
            total_rev = m_df['실결제 금액'].sum()
            
            # 월별/그룹별 매출액 집계
            stats = {'month': f'{month}월', 'total_revenue': total_rev}
            
            any_tag_filter = pd.Series([False] * len(m_df), index=m_df.index)
            
            for group in self.keyword_groups.keys():
                group_rev = m_df[m_df[f'tag_{group}']]['실결제 금액'].sum()
                stats[group] = group_rev
                stats[f'{group}_share'] = (group_rev / total_rev * 100).round(1) if total_rev > 0 else 0
                
                any_tag_filter = any_tag_filter | m_df[f'tag_{group}']
                
            # No Tag (어느 그룹에도 속하지 않음)
            no_tag_rev = m_df[~any_tag_filter]['실결제 금액'].sum()
            stats['No Tag'] = no_tag_rev
            stats['No Tag_share'] = (no_tag_rev / total_rev * 100).round(1) if total_rev > 0 else 0
            
            monthly_stats.append(stats)
            
        return pd.DataFrame(monthly_stats)

    def get_group_aov(self):
        """키워드 그룹별 평균 객단가(AOV) 비교"""
        aov_stats = {}
        
        for group in self.keyword_groups.keys():
            group_df = self.df[self.df[f'tag_{group}']]
            if len(group_df) > 0:
                aov = group_df['실결제 금액'].mean()
                aov_stats[group] = round(aov)
            else:
                aov_stats[group] = 0
                
        # No Tag 비교용
        all_tags = [f'tag_{g}' for g in self.keyword_groups.keys()]
        no_tag_df = self.df[~self.df[all_tags].any(axis=1)]
        aov_stats['No Tag'] = round(no_tag_df['실결제 금액'].mean()) if len(no_tag_df) > 0 else 0
        
        return aov_stats
