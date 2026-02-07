import pandas as pd

class CommerceAnalytics:
    def __init__(self, df):
        self.df = df

    def get_summary_metrics(self):
        """
        핵심 요약 지표 산출
        """
        total_revenue = self.df['실결제 금액'].sum()
        total_orders = self.df['주문번호'].nunique()
        total_customers = self.df['UID'].nunique()
        aov = total_revenue / total_orders if total_orders > 0 else 0
        
        # 재구매율 계산 (전체 고객 중 재구매 횟수가 1회 이상인 고객 비중)
        repurchase_customers = self.df[self.df['재구매 횟수'] > 0]['UID'].nunique()
        repurchase_rate = (repurchase_customers / total_customers * 100) if total_customers > 0 else 0
        
        return {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "total_customers": total_customers,
            "aov": aov,
            "repurchase_rate": repurchase_rate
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

    def get_top_products(self, n=10):
        """
        상위 판매 상품 TOP N
        """
        top_products = self.df.groupby('상품명')['실결제 금액'].sum().sort_values(ascending=False).head(n).reset_index()
        top_products.columns = ['product_name', 'revenue']
        return top_products

    def get_regional_sales(self):
        """
        지역별 매출 비중
        """
        regional_sales = self.df.groupby('광역지역(정식)')['실결제 금액'].sum().reset_index()
        regional_sales.columns = ['region', 'revenue']
        return regional_sales

    def get_rfm_segments(self):
        """
        RFM 세그먼테이션 (간이 버전)
        - Frequency: 재구매 횟수 기준
        - Monetary: 실결제 금액 합계 기준
        """
        rfm = self.df.groupby('UID').agg({
            '재구매 횟수': 'max',
            '실결제 금액': 'sum'
        }).reset_index()
        rfm.columns = ['UID', 'frequency', 'monetary']
        
        # 간단한 등급 부여 (예시)
        def segment_customer(row):
            if row['frequency'] >= 5 and row['monetary'] >= 100000:
                return 'VIP'
            elif row['frequency'] >= 2:
                return 'Loyal'
            elif row['frequency'] == 1:
                return 'Potential'
            else:
                return 'New'
        
        rfm['segment'] = rfm.apply(segment_customer, axis=1)
        return rfm.groupby('segment').size().reset_index(name='count')
