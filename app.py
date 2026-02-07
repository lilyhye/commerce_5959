import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
from datetime import datetime

# 배포 환경을 위한 경로 설정 최적화
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# 패키지 로드 확인 및 에러 핸들링
try:
    from src.data_loader import load_data, get_filtered_data
    from src.analytics import CommerceAnalytics
    from src.visualizer import (
        plot_daily_trend, plot_top_products, plot_regional_pie, 
        plot_rfm_scatter, plot_variety_repurchase_rate, 
        plot_order_count_dist, plot_interval_dist, 
        plot_seller_lifecycle, plot_keyword_heatmap,
        plot_margin_scatter, plot_product_margin_bar, 
        plot_repurchase_margin_bar, plot_matrix_bubble,
        plot_sk_comparison, plot_event_timeline, plot_purpose_bar,
        plot_loyalty_donut, plot_bep_gauge
    )
    from src.repurchase_analyzer import RepurchaseAnalyzer
    from src.rfm_season_analyzer import RFMSeasonAnalyzer
    from src.keyword_analyzer import KeywordRevenueAnalyzer
    from src.margin_analyzer import MarginAnalyzer
    from src.deep_dive_analyzer import DeepDiveAnalyzer

    from src.repurchase_analyzer import RepurchaseAnalyzer
    from src.rfm_season_analyzer import RFMSeasonAnalyzer
    from src.keyword_analyzer import KeywordRevenueAnalyzer
    from src.margin_analyzer import MarginAnalyzer
    from src.deep_dive_analyzer import DeepDiveAnalyzer
    from src.rfm_season_analyzer import RFMSeasonAnalyzer
    from src.keyword_analyzer import KeywordRevenueAnalyzer
    from src.margin_analyzer import MarginAnalyzer
    from src.deep_dive_analyzer import DeepDiveAnalyzer
except ImportError as e:
    st.error(f"모듈 로드 오류: {e}. 'src' 디렉토리가 app.py와 동일한 위치에 있는지 확인해주세요.")
    st.stop()

# 1. 페이지 설정
st.set_page_config(page_title="고급 커머스 분석 대시보드", layout="wide", initial_sidebar_state="expanded")

# 2. 데이터 로드 (캐싱 및 전역 사용)
@st.cache_data
def get_data():
    # 배포 환경 고려하여 상대 경로 사용 (로컬/서버 공통)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_dir, "project1_5959_cleaned ver1.0.csv")
    
    # 만약 데이터 폴더가 별도로 있다면 (설계안 기준)
    if not os.path.exists(file_path):
        file_path = os.path.join(base_dir, "data", "project1_5959_cleaned ver1.0.csv")
        
    return load_data(file_path)

df_raw = get_data()

if df_raw is not None:
    # 3. 사이드바 메인 컨트롤
    st.sidebar.title("🛠️ 분석 컨트롤 타워")
    
    # 날짜 범위
    min_date = df_raw['주문일'].min().date()
    max_date = df_raw['주문일'].max().date()
    date_range = st.sidebar.date_input("🗓️ 분석 기간", [min_date, max_date])
    
    # 셀러 필터 - NaN 제거 및 문자열 변환 후 정렬 (TypeError 방지)
    all_sellers = sorted([str(s) for s in df_raw['셀러명'].dropna().unique()])
    selected_sellers = st.sidebar.multiselect("🏪 셀러 선택 (미선택 시 전체)", all_sellers, default=[])
    
    # 취소 포함 여부
    include_canceled = st.sidebar.toggle("🚫 취소 주문 포함", value=False)
    
    # 데이터 필터링 (기본)
    start_date = date_range[0] if len(date_range) > 0 else None
    end_date = date_range[1] if len(date_range) > 1 else None
    df_filtered = get_filtered_data(df_raw, start_date, end_date, selected_sellers, include_canceled)
    
    # 4. 메인 제목
    st.title("🚀 E-Commerce 결합 분석 대시보드")
    st.markdown(f"**Data Span**: {min_date} ~ {max_date} | **Filtered View**: {start_date} ~ {end_date}")

    # 탭 구성
    tab_summary, tab_keyword, tab_retention, tab_seller, tab_margin, tab_deepdive = st.tabs([
        "📊 Overview", "🔍 Keyword Discovery", "💎 Customer Retention", "🏪 Seller Insights", "💰 Margin Analysis", "🔍 Deep Dive"
    ])

    # --- 탭 1: Overview ---
    with tab_summary:
        analytics = CommerceAnalytics(df_filtered)
        rep_analyzer = RepurchaseAnalyzer(df_filtered)
        
        metrics = analytics.get_summary_metrics()
        order_metrics = rep_analyzer.get_order_based_repurchase_metrics()
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("총 매출", f"{metrics['total_revenue']:,}원")
        c2.metric("재구매율 (주문 기준)", f"{order_metrics['repurchase_rate']:.1f}%")
        c3.metric("주문 건수", f"{metrics['total_orders']:,}건")
        c4.metric("평균 객단가", f"{int(metrics['aov']):,}원")
        
        st.subheader("📈 일자별 매출 및 주문 트렌드")
        from src.visualizer import plot_daily_trend # 상단 import 실패 시 대비
        daily_trend_df = analytics.get_daily_sales_order()
        st.plotly_chart(plot_daily_trend(daily_trend_df), use_container_width=True)
        
        col_list, col_pie = st.columns([2, 1])
        with col_list:
            st.subheader("🏆 TOP 10 상품")
            top_p = analytics.get_top_products(10)
            st.plotly_chart(plot_top_products(top_p), use_container_width=True)
        with col_pie:
            st.subheader("🗺️ 지역별 매출 비중")
            regional = analytics.get_regional_sales()
            st.plotly_chart(plot_regional_pie(regional), use_container_width=True)

    # --- 탭 2: Keyword Discovery (그룹별 통합 분석) ---
    with tab_keyword:
        st.subheader("🎯 키워드 그룹별 매출 영향도 분석")
        st.info("💡 상품명과 옵션명에 포함된 핵심 키워드를 5개 그룹(이벤트, 맛 강조, 가성비, 품종, 원산지)으로 분류하여 분석합니다.")
        
        # 키워드 분석 엔진 초기화 및 태깅
        kw_analyzer = KeywordRevenueAnalyzer(df_filtered)
        df_tagged = kw_analyzer.tag_keywords()
        
        # 1. 월별 매출 기여도 추이 (Stacked Bar)
        # 실제 메서드명: analyze_monthly_contribution
        monthly_cont = kw_analyzer.analyze_monthly_contribution()
        
        # 기여도(Share) 컬럼만 추출하여 시각화
        share_cols = [c for c in monthly_cont.columns if '_share' in c]
        # '이벤트_share' -> '이벤트' 로 이름 변경
        plot_df = monthly_cont[['month'] + share_cols].copy()
        plot_df.columns = ['월'] + [c.replace('_share', '') for c in share_cols]
        
        # 시각화를 위해 데이터 재구조화 (Melt)
        melted_cont = plot_df.melt(id_vars=['월'], var_name='키워드 그룹', value_name='매출 비중(%)')
        
        fig_cont = px.bar(melted_cont, x='월', y='매출 비중(%)', color='키워드 그룹',
                          title="월별 키워드 그룹 매출 기여도 추이",
                          barmode='stack', color_discrete_sequence=px.colors.qualitative.Pastel)
        fig_cont.update_layout(yaxis_range=[0, 100])
        st.plotly_chart(fig_cont, use_container_width=True)
        
        # 2. 객단가 및 성과 지표 비교
        col_aov, col_desc = st.columns([2, 1])
        
        with col_aov:
            st.subheader("💰 그룹별 평균 객단가(AOV) 비교")
            # 실제 메서드명: get_group_aov (딕셔너리 반환)
            aov_dict = kw_analyzer.get_group_aov()
            aov_df = pd.DataFrame(list(aov_dict.items()), columns=['키워드 그룹', 'AOV'])
            
            fig_aov = px.bar(aov_df, x='AOV', y='키워드 그룹', orientation='h',
                             title="키워드 그룹별 인당 평균 결제액",
                             color='AOV', color_continuous_scale='Viridis')
            st.plotly_chart(fig_aov, use_container_width=True)
            
        with col_desc:
            st.subheader("📝 분석 인사이트")
            st.markdown("""
            - **태그 중복 허용**: 하나의 상품이 여러 키워드 그룹(예: '제주' + '당도')에 속할 경우 각 그룹 매출에 중복 합산됩니다.
            - **주도적 키워드 발굴**: 매출 비중이 가장 큰 그룹을 파악하여 광고 소구점으로 활용하세요.
            - **고단가 전략**: AOV가 유난히 높은 키워드 그룹(주로 '품종'이나 '맛 강조')은 프리미엄 마케팅에 적합합니다.
            """)
            
        # 3. 상세 분석 섹션 (Manual Search 유지)
        st.divider()
        with st.expander("🔎 특정 키워드 개별 심층 검색 (AD-HOC)"):
            search_query = st.text_input("검색어를 입력하세요 (예: 꿀, 1+1, 실속)", "꿀")
            if search_query:
                df_search = df_filtered[df_filtered['상품명'].str.contains(search_query, case=False, na=False) | 
                                        df_filtered['고객선택옵션'].str.contains(search_query, case=False, na=False)]
                if not df_search.empty:
                    s1, s2, s3 = st.columns(3)
                    s1.metric("검색 주문수", f"{len(df_search):,}건")
                    s2.metric("평균 결제액", f"{int(df_search['실결제 금액'].mean()):,}원")
                    s3.metric("취소율", f"{(df_search['취소여부_bool'].mean()*100):.1f}%")
                    
                    # 키워드 기반 주문/매출 트렌드 (요청사항 1)
                    st.markdown(f"#### 📈 '{search_query}' 기반 주문/매출 트렌드")
                    search_analytics = CommerceAnalytics(df_search)
                    search_trend = search_analytics.get_daily_sales_order()
                    from src.visualizer import plot_daily_trend
                    st.plotly_chart(plot_daily_trend(search_trend), use_container_width=True)
                    
                    st.dataframe(df_search.sort_values('주문일', ascending=False).head(20), use_container_width=True)
                else:
                    st.warning("결과가 없습니다.")

    # --- 탭 3: Customer Retention (RFM & Repurchase) ---
    with tab_retention:
        st.subheader("💎 재구매 고객 심층 분석")
        rep_analyzer = RepurchaseAnalyzer(df_filtered)
        
        # 1. 재구매 행동 지표 요약
        rep_sum = rep_analyzer.get_repurchase_metrics_summary()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("총 재구매 고객수", f"{rep_sum['total_repurchasers']:,}명")
        m2.metric("평균 주문횟수", f"{rep_sum['avg_orders']}회")
        m3.metric("최대 주문횟수", f"{rep_sum['max_orders']}회")
        m4.metric("평균 구매주기", f"{rep_sum['avg_cycle']}일")

        st.divider()
        
        # 2. 분포 분석 (품종별/주문횟수별/간격별)
        r_col1, r_col2 = st.columns(2)
        with r_col1:
            from src.visualizer import plot_variety_repurchase_rate, plot_order_count_dist, plot_interval_dist
            var_rep = rep_analyzer.analyze_order_repurchase_by_dimension('품종')
            st.plotly_chart(plot_variety_repurchase_rate(var_rep), use_container_width=True)
            
            st.subheader("🔄 재구매 고객이 많이 찾는 품종 (TOP 5)")
            item_flow = rep_analyzer.analyze_item_flow()
            st.table(item_flow['repurchase_top'])
            
        with r_col2:
            order_dist = rep_analyzer.get_order_count_dist()
            st.plotly_chart(plot_order_count_dist(order_dist), use_container_width=True)
            
            interval_data = rep_analyzer.get_repurchase_interval_data()
            st.plotly_chart(plot_interval_dist(interval_data), use_container_width=True)

        st.divider()
        
        # 3. RFM 분석 고도화
        st.subheader("🎯 RFM 고객 세분화 분석")
        rfm_analyzer = RFMSeasonAnalyzer(df_filtered)
        rfm_data = rfm_analyzer.calculate_rfm()
        
        rfm_left, rfm_right = st.columns([1, 2])
        with rfm_left:
            grade_stats = rfm_analyzer.get_grade_stats(rfm_data)
            st.markdown("#### 고객 세그먼트 비중")
            st.dataframe(grade_stats[['grade', 'customer_count', 'revenue_share']], hide_index=True)
        with rfm_right:
            from src.visualizer import plot_rfm_scatter
            st.plotly_chart(plot_rfm_scatter(rfm_data), use_container_width=True)

        # 4. 셀러별 재구매율 현황 (주문 기준)
        st.subheader("🏢 셀러별 재구매율 현황 (주문 기준 Top 20)")
        seller_rep = rep_analyzer.analyze_order_repurchase_by_dimension('셀러명')
        st.dataframe(seller_rep.head(20), use_container_width=True)

    # --- 탭 4: Seller Insights ---
    with tab_seller:
        from src.seller_analyzer import SellerAnalyzer
        seller_analyzer = SellerAnalyzer(df_filtered)
        
        # 1. 월별 셀러 활동 분석
        st.subheader("📈 셀러 월별 활동 및 유입/이탈 추이")
        lifecycle_df = seller_analyzer.analyze_seller_lifecycle()
        
        l_col1, l_col2 = st.columns([2, 1])
        with l_col1:
            from src.visualizer import plot_seller_lifecycle
            st.plotly_chart(plot_seller_lifecycle(lifecycle_df), use_container_width=True)
        with l_col2:
            st.markdown("#### 월별 셀러 활동 지표 요약")
            st.table(lifecycle_df[['month', 'active_count', 'new_count', 'churn_count']])
            
        st.info("💡 **셀러 성장성 분석 및 마케팅 제언**: 신규 셀러 유입이 정체될 경우 입점 캠페인을, 이탈이 늘어날 경우 수수료 정책 또는 셀러 지원 프로그램을 점검해야 합니다.")
        
        st.divider()
        
        # 2. 키워드 활용 패턴 (Heatmap)
        st.subheader("🔥 매출 상위 30위 셀러의 키워드 활용 패턴")
        from src.visualizer import plot_keyword_heatmap
        heatmap_matrix = seller_analyzer.get_keyword_heatmap_matrix()
        if not heatmap_matrix.empty:
            st.plotly_chart(plot_keyword_heatmap(heatmap_matrix), use_container_width=True)
            
            st.subheader("📋 셀러별 키워드 활용 상세 (비중)")
            # 각 행(셀러)별 합계로 나누어 비중 계산
            heatmap_share = heatmap_matrix.div(heatmap_matrix.sum(axis=1), axis=0) * 100
            st.dataframe(heatmap_share.round(1), use_container_width=True)
        else:
            st.warning("분석 가능한 키워드 데이터가 부족합니다.")

    # --- 탭 5: Margin Analysis (신규 추가) ---
    with tab_margin:
        st.subheader("💰 수익성 및 마진율 심층 분석")
        
        # 0. 데이터 준비 (재구매 플래그 포함)
        rep_analyzer = RepurchaseAnalyzer(df_filtered)
        order_metrics = rep_analyzer.get_order_based_repurchase_metrics()
        # RepurchaseAnalyzer가 df_filtered를 인플레이스로 수정하여 
        # is_repurchase_order 컬럼이 존재함
        
        margin_analyzer = MarginAnalyzer(df_filtered)
        margin_summary = margin_analyzer.get_margin_summary()
        
        # 1. 마진 요약 KPI
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("전체 평균 마진율", f"{margin_summary['avg_margin_rate']}%")
        k2.metric("전체 중앙값 마진율", f"{margin_summary['median_margin_rate']}%")
        k3.metric("역마진 주문건수", f"{margin_summary['negative_margin_count']:,}건", delta_color="inverse")
        k4.metric("총 마진액 합계", f"{margin_summary['total_margin_amount']:,}원")
        
        st.divider()
        
        # 2. 셀러 및 상품별 마진 분석
        mc1, mc2 = st.columns(2)
        with mc1:
            st.subheader("👨‍🏫 셀러별 매출 vs 마진율 산점도")
            seller_margin = margin_analyzer.get_seller_margin_performance()
            st.plotly_chart(plot_margin_scatter(seller_margin), use_container_width=True)
            
        with mc2:
            st.subheader("📦 상위 판매 상품 마진율 현황")
            prod_margin = margin_analyzer.get_product_margin_performance(n=15)
            st.plotly_chart(plot_product_margin_bar(prod_margin), use_container_width=True)
            
        st.divider()
        
        # 3. 재구매 교차 분석
        st.subheader("🔄 재구매 여부에 따른 수익성 비교")
        rc1, rc2 = st.columns([1, 2])
        with rc1:
            st.markdown("#### 마진율 비교 (주문 기준)")
            rep_margin_comp = margin_analyzer.get_repurchase_margin_comparison()
            if not rep_margin_comp.empty:
                st.plotly_chart(plot_repurchase_margin_bar(rep_margin_comp), use_container_width=True)
            else:
                st.info("재구매 데이터가 충분하지 않습니다.")
        with rc2:
            st.markdown("#### 💡 분석 인사이트")
            st.info("""
            - **재구매 주문의 마진율**: 단일 구매 대비 재구매 주문의 마진율이 낮다면, 재구매 유도를 위한 과도한 쿠폰/할인이 적용되고 있는지 점검이 필요합니다.
            - **수익성 균형**: 반대로 재구매 주문의 마진율이 높다면, 충성 고객들이 고마진 상품을 더 선호한다는 의미로 프리미엄 전략 강화가 유리합니다.
            """)

        st.divider()
        
        # 4. 의사결정 매트릭스
        st.subheader("🎯 상품 의사결정 매트릭스 (판매량 x 마진율)")
        matrix_df = margin_analyzer.get_decision_matrix()
        
        m_col1, m_col2 = st.columns([2, 1])
        with m_col1:
            st.plotly_chart(plot_matrix_bubble(matrix_df), use_container_width=True)
        with m_col2:
            st.markdown("#### 영역별 전략 제언")
            st.info("**고판매·고마진**: 효자 상품군입니다. 재고를 안정적으로 확보하고 노출을 지속 유지하세요.")
            st.warning("**고판매·저마진**: 매출은 높으나 실속이 적습니다. 프로모션 비중을 줄이거나 업셀링을 유도하세요.")
            st.success("**저판매·고마진**: 잠재력이 높습니다. 광고 집행이나 메인 페이지 노출을 통해 판매량을 끌어올리세요.")
            st.error("**저판매·저마진**: 구조적 개선이 필요합니다. 품종 변경이나 원가 절감을 검토하세요.")

    # --- 탭 6: Deep Dive (심화 분석 통합) ---
    with tab_deepdive:
        st.subheader("🔭 차원별 심화 분석 및 시뮬레이션")
        deep_analyzer = DeepDiveAnalyzer(df_filtered)
        
        # 내부 서브 탭 구성
        sub_geo, sub_event, sub_purpose, sub_loyalty, sub_sim = st.tabs([
            "📍 지역 x 셀러", "🎉 이벤트 효과", "🎁 구매 목적", "🤝 셀러 로열티", "📈 수익성 시뮬레이션"
        ])
        
        with sub_geo:
            st.markdown("#### 📍 지역별 셀러 영향력 및 성과 비교")
            geo_seller, sk_comp = deep_analyzer.analyze_geo_seller()
            
            g_col1, g_col2 = st.columns([1, 2])
            with g_col1:
                st.write("**서울 vs 경기 지표 비교**")
                st.dataframe(sk_comp, hide_index=True)
                st.info("💡 **수도권 집중도**: 서울과 경기의 객단가 차이를 분석하여 지역 타겟팅 광고 비중을 결정할 수 있습니다.")
            with g_col2:
                st.plotly_chart(plot_sk_comparison(df_filtered[df_filtered['광역지역(정식)'].isin(['서울특별시', '경기도'])]), use_container_width=True)
            
            st.write("**지역별 Top 셀러 기여도 (상위 5위)**")
            st.dataframe(geo_seller.groupby('광역지역(정식)').head(5), use_container_width=True)

        with sub_event:
            st.markdown("#### 🎉 이벤트 캠페인 전/후 성과 진단")
            event_stats = deep_analyzer.analyze_event_effect()
            if not event_stats.empty:
                e_col1, e_col2 = st.columns([2, 1])
                with e_col1:
                    st.plotly_chart(plot_event_timeline(event_stats), use_container_width=True)
                with e_col2:
                    st.write("**이벤트 단계별 요약**")
                    st.table(event_stats)
                
                st.success(f"💡 **이벤트 인사이트**: 이벤트 기간 동안 매출이 평소 대비 얼마나 상승했는지, 마진율 희생 정도는 적절했는지 확인하세요.")
            else:
                st.warning("분석 가능한 이벤트 데이터(이벤트명 포함)가 부족합니다.")

        with sub_purpose:
            st.markdown("#### 🎁 구매 목적 기반 분석 (선물용 vs 가정용)")
            purpose_df = deep_analyzer.analyze_purchase_purpose()
            
            p_col1, p_col2 = st.columns(2)
            with p_col1:
                st.plotly_chart(plot_purpose_bar(purpose_df), use_container_width=True)
            with p_col2:
                st.write("**목적별 상세 지표**")
                st.dataframe(purpose_df, hide_index=True)
                st.info("💡 **선물 시장 공략**: 선물용 주문의 AOV가 높다면 선물 포장 옵션 유료화나 프리미엄 라인 강화가 수익성에 유리합니다.")

        with sub_loyalty:
            st.markdown("#### 🤝 셀러 충성도 및 유입 채널별 가치")
            loyalty_df, channel_ltv = deep_analyzer.analyze_seller_loyalty()
            
            l_col1, l_col2 = st.columns(2)
            with l_col1:
                st.plotly_chart(plot_loyalty_donut(loyalty_df), use_container_width=True)
            with l_col2:
                st.write("**채널별 고객 평생 가치 (LTV)**")
                st.bar_chart(channel_ltv.set_index('판매채널')['LTV'])
            
            st.divider()
            st.write("**💡 셀러 로열티 인사이트**")
            st.markdown("""
            - **동일 셀러 재구매**: 특정 브랜드(셀러)에 팬덤이 형성되어 있음을 의미합니다.
            - **교차 셀러 재구매**: 고객이 우리 플랫폼 자체는 신뢰하나, 품목에 따라 여러 셀러를 이동하며 구매하고 있습니다.
            """)

        with sub_sim:
            st.markdown("#### 📈 마진 변화에 따른 손익분기(BEP) 시뮬레이션")
            
            s_col1, s_col2 = st.columns([1, 2])
            with s_col1:
                st.write("**시뮬레이션 설정**")
                margin_drop = st.slider("예상 마진율 하락폭 (%)", min_value=0.0, max_value=20.0, value=5.0, step=0.5)
                
                growth_needed = deep_analyzer.simulate_bep(margin_drop)
                st.plotly_chart(plot_bep_gauge(growth_needed), use_container_width=True)
            
            with s_col2:
                st.markdown("#### 🛠️ 원가 상승 시나리오 분석")
                st.write(f"만약 원가 상승이나 할인 경쟁으로 인해 전체 마진율이 **{margin_drop}%p** 하락한다면:")
                if isinstance(growth_needed, float):
                    st.error(f"기존의 영업이익을 유지하기 위해 최소 **{growth_needed}%**의 추가 매출 성장이 필요합니다.")
                    st.info("👉 **전략적 제언**: 매출 성장률을 달성하기 어렵다면, 고마진 상품군으로의 믹스 개선(Mix Improvement)이 시급합니다.")
                else:
                    st.critical("해당 마진 하락 시 구조적 역마진이 발생하여 매출 성장만으로는 이익 보전이 불가능합니다.")
                
                st.divider()
                st.write("**순이익률 구간별 매출 비중**")
                profit_dist = deep_analyzer.get_profit_distribution()
                st.dataframe(profit_dist, hide_index=True)

else:
    st.error("데이터 로드에 실패했습니다. 파일 경로를 확인해주세요.")
