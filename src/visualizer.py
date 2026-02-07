import plotly.express as px
import plotly.graph_objects as go

def plot_daily_trend(df):
    """
    일별 매출 및 주문 건수 이중 축 트렌드
    """
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['date'], y=df['revenue'], name='매출액', line=dict(color='#007BFF')))
    fig.add_trace(go.Scatter(x=df['date'], y=df['order_count'], name='주문수', yaxis='y2', line=dict(color='#FF4B4B')))
    
    fig.update_layout(
        title='일자별 매출 및 주문 건수 추이',
        yaxis=dict(title='매출액(원)'),
        yaxis2=dict(title='주문 건수', overlaying='y', side='right'),
        template='plotly_white', legend=dict(orientation="h")
    )
    return fig

def plot_variety_repurchase_rate(df):
    """품종별 재구매율 Top 10"""
    fig = px.bar(df.head(10), x='repurchase_rate', y='품종', orientation='h',
                 title='품종별 재구매율 TOP 10',
                 labels={'repurchase_rate': '재구매율(%)', '품종': '품종'},
                 color='repurchase_rate', color_continuous_scale='Reds')
    return fig

def plot_order_count_dist(df):
    """주문 횟수별 고객 비중"""
    fig = px.pie(df, values='count', names='unique_days', title='고객별 총 주문(방문) 횟수 비중',
                 hole=0.4, color_discrete_sequence=px.colors.sequential.Teal)
    return fig

def plot_interval_dist(series):
    """구매 간격 분포 히스토그램"""
    fig = px.histogram(series, title='재구매 고객 구매 간격 분포 (Days)',
                       labels={'value': '일수', 'count': '빈도'},
                       color_discrete_sequence=['#17A2B8'], nbins=30)
    return fig

def plot_rfm_scatter(df):
    """RFM 세그먼트 산점도 (Frequency vs Monetary)"""
    fig = px.scatter(df, x='frequency', y='monetary', color='grade',
                     size='monetary', hover_name='phone_norm',
                     title='RFM 고객 세그먼트 산점도 (빈도 vs 금액)',
                     labels={'frequency': '주문 빈도', 'monetary': '누적 매출액'},
                     log_y=True) # 금액 격차가 클 경우 로그 스케일
    return fig

def plot_seller_lifecycle(df):
    """셀러 생애주기 워크플로우 (활동/신규/이탈)"""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df['month'], y=df['active_count'], name='활동 셀러', marker_color='#007BFF'))
    fig.add_trace(go.Bar(x=df['month'], y=df['new_count'], name='신규 셀러', marker_color='#28A745'))
    fig.add_trace(go.Bar(x=df['month'], y=df['churn_count'], name='이탈 셀러', marker_color='#DC3545'))
    fig.update_layout(title='월별 셀러 활동 현황', barmode='group', template='plotly_white')
    return fig

def plot_keyword_heatmap(df):
    """셀러별 키워드 활용 패턴 히트맵"""
    fig = px.imshow(df, color_continuous_scale='YlGnBu',
                    title='상위 30위 셀러별 키워드 활용 패턴 (매출 가중치)',
                    labels=dict(x="키워드", y="셀러명", color="매출액"))
    return fig

def plot_margin_scatter(df):
    """매출 vs 마진율 산점도 (셀러별)"""
    fig = px.scatter(df, x='revenue', y='margin_rate', size='revenue',
                     color='margin_rate', hover_name='셀러명',
                     title='셀러별 매출 규모 vs 마진율 성과',
                     labels={'revenue': '매출액', 'margin_rate': '마진율(%)'},
                     color_continuous_scale='Portland')
    fig.add_hline(y=df['margin_rate'].median(), line_dash="dot", annotation_text="중앙값 마진율")
    return fig

def plot_product_margin_bar(df):
    """상품별 마진율 바 차트"""
    fig = px.bar(df, x='margin_rate', y='상품명', orientation='h',
                 title='판매량 상위 상품의 마진율 현황',
                 labels={'margin_rate': '마진율(%)', '상품명': '상품명'},
                 color='margin_rate', color_continuous_scale='RdYlGn')
    return fig

def plot_repurchase_margin_bar(df):
    """재구매 여부별 마진율 비교"""
    fig = px.bar(df, x='type', y='margin_rate', 
                 title='재구매 vs 단일 구매 주문 마진율 비교',
                 labels={'margin_rate': '마진율(%)', 'type': '구분'},
                 color='type', color_discrete_map={'재구매 주문': '#28A745', '단일 주문': '#6C757D'})
    return fig

def plot_matrix_bubble(df):
    """판매량 vs 마진율 의사결정 매트릭스 버블 차트"""
    fig = px.scatter(df, x='주문-취소 수량', y='margin_rate', 
                     color='segment', size='revenue', hover_name='상품명',
                     title='상품 의사결정 매트릭스 (판매량-마진율)',
                     labels={'주문-취소 수량': '판매 수량', 'margin_rate': '마진율(%)'})
    return fig

def plot_sk_comparison(df):
    """서울 vs 경기 가격/무게 비교 박스플롯"""
    # 원본 데이터(df)가 필요함
    fig = px.box(df, x='광역지역(정식)', y='실결제 금액', color='광역지역(정식)',
                 title='서울 vs 경기 결제 가격대 분포',
                 labels={'실결제 금액': '결제액(원)', '광역지역(정식)': '지역'})
    return fig

def plot_event_timeline(df):
    """이벤트 전/중/후 지표 추이"""
    fig = px.line(df, x='기간', y='매출액', text='매출액',
                  title='이벤트 전/중/후 매출액 변화',
                  labels={'매출액': '매출액(원)'}, markers=True)
    fig.update_traces(textposition="top center")
    return fig

def plot_purpose_bar(df):
    """구매목적별 지표 비교"""
    fig = px.bar(df, x='구분', y='실결제 금액', 
                 title='선물용 vs 가정용 평균 주문액 비교',
                 labels={'실결제 금액': '평균 주문액(원)'},
                 color='구분', color_discrete_map={'선물용': '#FFD700', '가정용': '#C0C0C0'})
    return fig

def plot_loyalty_donut(df):
    """동일 셀러 vs 교차 셀러 재구매 비중"""
    fig = px.pie(df, values='고객수', names='구분', hole=0.5,
                 title='재구매 고객 로열티 구조 (동일 vs 교차)',
                 color_discrete_sequence=px.colors.qualitative.Set3)
    return fig

def plot_bep_gauge(required_growth):
    """BEP 시뮬레이션 게이지 차트"""
    if isinstance(required_growth, str): # "역마진" 등 에러 메시지
        return go.Figure().update_layout(title=required_growth)
        
    fig = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = required_growth,
        title = {'text': "마진 보존을 위한 필요 매출 성장률 (%)"},
        delta = {'reference': 0},
        gauge = {
            'axis': {'range': [None, 100]},
            'steps': [
                {'range': [0, 20], 'color': "lightgray"},
                {'range': [20, 50], 'color': "gray"}],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 50}}))
    return fig

def plot_top_products(df):
    """상위 상품 바 차트 (복구)"""
    fig = px.bar(df, x='revenue', y='product_name', 
                 title='상품별 매출 TOP 10',
                 orientation='h',
                 labels={'revenue': '매출액(원)', 'product_name': '상품명'},
                 color='revenue',
                 color_continuous_scale='Blues')
    fig.update_layout(yaxis={'categoryorder':'total ascending'})
    return fig

def plot_regional_pie(df):
    """지역별 매출 비중 파이 차트 (복구)"""
    fig = px.pie(df, values='revenue', names='region', 
                 title='지역별 매출 비중',
                 hole=0.4,
                 color_discrete_sequence=px.colors.sequential.RdBu)
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig
