import pandas as pd
import numpy as np

def load_data(file_path):
    """
    CSV 데이터를 로드하고 기본적인 전처리를 수행합니다.
    """
    try:
        df = pd.read_csv(file_path)
        
        # 1. 날짜 데이터 변환
        df['주문일'] = pd.to_datetime(df['주문일'])
        
        # 2. 금액 데이터 수치화 (콤마 제거 후 정수 변환)
        cols_to_fix = ['결제금액', '주문취소 금액', '실결제 금액', '판매단가', '공급단가']
        for col in cols_to_fix:
            if df[col].dtype == 'object':
                df[col] = df[col].str.replace(',', '').astype(float).fillna(0).astype(int)
        
        # 3. 취소 여부 전처리 (N/Y -> Boolean)
        df['취소여부_bool'] = df['취소여부'].apply(lambda x: True if x == 'Y' else False)
        
        # 4. 재구매 고객 여부 (기존 컬럼 활용 및 UID 기준 검증)
        # '재구매 횟수' 컬럼이 이미 존재하므로 이를 수치형으로 확정
        df['재구매 횟수'] = pd.to_numeric(df['재구매 횟수'], errors='coerce').fillna(0).astype(int)
        
        return df
    except Exception as e:
        print(f"Error loading data: {e}")
        return None

def get_filtered_data(df, start_date=None, end_date=None, sellers=None, include_canceled=False):
    """
    사용자 필터에 따른 데이터 필터링 기능을 제공합니다.
    """
    filtered_df = df.copy()
    
    # 날짜 필터
    if start_date and end_date:
        filtered_df = filtered_df[(filtered_df['주문일'].dt.date >= start_date) & 
                                 (filtered_df['주문일'].dt.date <= end_date)]
    
    # 셀러 필터
    if sellers:
        filtered_df = filtered_df[filtered_df['셀러명'].isin(sellers)]
        
    # 취소 데이터 제외 필터
    if not include_canceled:
        filtered_df = filtered_df[filtered_df['취소여부_bool'] == False]
        
    return filtered_df
