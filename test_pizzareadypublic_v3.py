# -*- encoding=utf8 -*-
"""
Pizza Ready - 자동화 테스트 스크립트
이미지 인식 기반 네비게이션으로 좌표 누적 오차 문제 해결

[사전 준비]
Airtest IDE에서 아래 TPL_ 변수에 해당하는 스크린샷을 캡처하여
tpl 이미지 파일로 교체해야 합니다.
"""
__author__ = "Supercent"

from airtest.core.api import *

connect_device("Android:///")


# ============================================================
# 조이스틱 설정
# ============================================================
# Pizza Ready는 화면 왼쪽 하단에 가상 조이스틱이 있음
# 조이스틱 중심 좌표 (기기 해상도에 맞게 조정)

JOYSTICK_CENTER = (200, 1800)
JOYSTICK_RADIUS = 150  # 조이스틱 반경

# 8방향 + 정지
DIRECTION = {
    "up":         (JOYSTICK_CENTER[0], JOYSTICK_CENTER[1] - JOYSTICK_RADIUS),
    "down":       (JOYSTICK_CENTER[0], JOYSTICK_CENTER[1] + JOYSTICK_RADIUS),
    "left":       (JOYSTICK_CENTER[0] - JOYSTICK_RADIUS, JOYSTICK_CENTER[1]),
    "right":      (JOYSTICK_CENTER[0] + JOYSTICK_RADIUS, JOYSTICK_CENTER[1]),
    "up_left":    (JOYSTICK_CENTER[0] - JOYSTICK_RADIUS, JOYSTICK_CENTER[1] - JOYSTICK_RADIUS),
    "up_right":   (JOYSTICK_CENTER[0] + JOYSTICK_RADIUS, JOYSTICK_CENTER[1] - JOYSTICK_RADIUS),
    "down_left":  (JOYSTICK_CENTER[0] - JOYSTICK_RADIUS, JOYSTICK_CENTER[1] + JOYSTICK_RADIUS),
    "down_right": (JOYSTICK_CENTER[0] + JOYSTICK_RADIUS, JOYSTICK_CENTER[1] + JOYSTICK_RADIUS),
}


# ============================================================
# 헬퍼 함수
# ============================================================

def joystick_move(direction, duration=2.0):
    """조이스틱을 특정 방향으로 조작"""
    dest = DIRECTION[direction]
    swipe(JOYSTICK_CENTER, dest, duration=duration)
    sleep(0.3)


def move_until_appear(target_tpl, direction, max_attempts=15,
                      move_duration=2.0, msg=""):
    """
    목표 이미지가 화면에 나타날 때까지 조이스틱 반복 조작.
    용도: 새 구역으로 이동하여 설치 지점을 찾을 때
    """
    for attempt in range(max_attempts):
        if exists(target_tpl):
            print(f"✅ {msg} - 목표 발견 ({attempt+1}회)")
            return True
        joystick_move(direction, duration=move_duration)
        print(f"🔍 {msg} - 탐색 중 ({attempt+1}/{max_attempts})")
    print(f"⚠️ {msg} - {max_attempts}회 시도 후 미발견")
    return False


def move_to_target(target_tpl, direction, max_attempts=10,
                   move_duration=1.5, msg=""):
    """
    목표 이미지가 화면에서 사라질 때까지(= 위에 올라섬) 조이스틱 반복 조작.
    용도: 설치 지점, 돈더미 위에 캐릭터를 올릴 때
    (캐릭터가 올라서면 설치/수집 애니메이션이 발생하며 마커가 사라짐)
    """
    for attempt in range(max_attempts):
        if not exists(target_tpl):
            print(f"✅ {msg} - 도달 완료 ({attempt+1}회)")
            return True
        joystick_move(direction, duration=move_duration)
        print(f"➡️ {msg} - 접근 중 ({attempt+1}/{max_attempts})")
    print(f"⚠️ {msg} - {max_attempts}회 시도 후 미도달")
    return False


def navigate_to(target_tpl, direction, max_search=15, max_approach=10,
                search_duration=2.0, approach_duration=1.5, msg=""):
    """
    탐색 + 도달을 한번에 처리하는 통합 네비게이션.
    1) 목표가 보일 때까지 이동 (move_until_appear)
    2) 목표 위에 올라설 때까지 이동 (move_to_target)
    """
    # 이미 목표 위에 있는 경우
    if not exists(target_tpl):
        print(f"✅ {msg} - 이미 목표 지점에 있음")
        return True

    # 1단계: 목표 찾기
    found = move_until_appear(target_tpl, direction,
                              max_attempts=max_search,
                              move_duration=search_duration,
                              msg=f"{msg} [탐색]")
    if not found:
        return False

    # 2단계: 목표 도달
    arrived = move_to_target(target_tpl, direction,
                             max_attempts=max_approach,
                             move_duration=approach_duration,
                             msg=f"{msg} [접근]")
    return arrived


def safe_touch(template, timeout=10, msg=""):
    """템플릿 대기 후 터치. UI 버튼용."""
    try:
        pos = wait(template, timeout=timeout)
        touch(pos)
        print(f"✅ {msg}")
        return True
    except TargetNotFoundError:
        print(f"⚠️ {msg} - 미발견 (timeout={timeout}s)")
        return False


def safe_exists(template, msg=""):
    """있으면 터치, 없으면 스킵. 광고/보상 팝업용."""
    target = exists(template)
    if target:
        touch(target)
        print(f"✅ {msg}")
        return True
    else:
        print(f"⏭ {msg} - 스킵")
        return False


def wait_for_animation(duration=3.0):
    """설치/업그레이드 애니메이션 대기"""
    sleep(duration)


# ============================================================
# 스크린 템플릿
# ============================================================
# [중요] 아래 png 파일명은 Airtest IDE에서 캡처한 실제 이미지로 교체 필요
#
# 캡처 팁:
# - 설치 지점: 분홍 화살표 + 비용(50, 100 등) 마커를 포함해서 캡처
# - 퀘스트 아이콘: 화면 상단 미션 표시 영역
# - UI 버튼: 팝업 내 버튼만 정확히 캡처

# --- 앱 & 공통 ---
TPL_APP_ICON = Template(r"tpl1746680027562.png", record_pos=(-0.346, -0.371), resolution=(1080, 2400))
TPL_ADS_CLOSE = Template(r"tpl1748340468070.png", record_pos=(0.355, -0.978), resolution=(1080, 2400))
TPL_OFFLINE_REWARD = Template(r"tpl1746680138516.png", record_pos=(0.001, 0.596), resolution=(1080, 2400))

# --- 게임 내 설치 지점 (분홍 화살표 마커) ---
# TODO: Airtest IDE에서 각 설치 지점 스크린샷 캡처 후 교체
TPL_SPOT_MONEY = Template(r"spot_money_pile.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_DOOR = Template(r"spot_door.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_TABLE = Template(r"spot_table.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_PIZZA_MACHINE = Template(r"spot_pizza_machine.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_COUNTER = Template(r"spot_counter.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_TRASH = Template(r"spot_trash_can.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_TABLE_2 = Template(r"spot_table_2.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_TABLE_3 = Template(r"spot_table_3.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_TABLE_4 = Template(r"spot_table_4.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_FURNACE_2 = Template(r"spot_furnace_2.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_DRIVE_THRU = Template(r"spot_drive_thru.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_PACKAGE_TABLE = Template(r"spot_package_table.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))

# --- 게임 내 상호작용 대상 ---
TPL_PIZZA_READY = Template(r"pizza_ready_on_oven.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_DIRTY_TABLE = Template(r"dirty_table.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_CUSTOMER_WAITING = Template(r"customer_waiting.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SELL_COUNTER = Template(r"sell_counter_spot.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))

# --- 퀘스트 표시 (화면 상단) ---
TPL_QUEST_INSTALL_MACHINE = Template(r"quest_install_machine.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_QUEST_INSTALL_COUNTER = Template(r"quest_install_counter.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_QUEST_SERVE = Template(r"quest_serve_customer.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))

# --- 사무실 & 업그레이드 ---
TPL_SPOT_NEW_AREA = Template(r"spot_new_area.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_HR_OFFICE = Template(r"spot_hr_office.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))
TPL_SPOT_UPGRADE_OFFICE = Template(r"spot_upgrade_office.png", threshold=0.7, record_pos=(0, 0), resolution=(1080, 2400))

# --- UI 버튼 (기존 캡처 이미지 유지) ---
TPL_MENU_1 = Template(r"tpl1749042667145.png", record_pos=(-0.001, 0.388), resolution=(1080, 2400))
TPL_MENU_2 = Template(r"tpl1749042686153.png", record_pos=(-0.153, -0.911), resolution=(1080, 2400))
TPL_MENU_3 = Template(r"tpl1749042700315.png", record_pos=(-0.227, 0.075), resolution=(1080, 2400))
TPL_MENU_4 = Template(r"tpl1749042717128.png", record_pos=(-0.443, -0.956), resolution=(1080, 2400))
TPL_HR_ENTER = Template(r"tpl1751462777166.png", record_pos=(0.126, 0.422), resolution=(1080, 2400))
TPL_HR_CONFIRM = Template(r"tpl1751462849771.png", record_pos=(-0.441, -0.875), resolution=(1080, 2400))
TPL_UPGRADE_1 = Template(r"tpl1751507138180.png", record_pos=(-0.001, 0.736), resolution=(1080, 2400))
TPL_UPGRADE_2 = Template(r"tpl1751507166385.png", record_pos=(0.419, 0.158), resolution=(1080, 2400))
TPL_UPGRADE_3 = Template(r"tpl1751507248617.png", record_pos=(-0.005, 0.484), resolution=(1080, 2400))
TPL_COUNTER_1 = Template(r"tpl1751509252030.png", record_pos=(-0.31, 0.428), resolution=(1080, 2400))
TPL_COUNTER_2 = Template(r"tpl1751509288122.png", record_pos=(0.005, 0.443), resolution=(1080, 2400))
TPL_COUNTER_3 = Template(r"tpl1751509311297.png", record_pos=(0.315, 0.422), resolution=(1080, 2400))
TPL_COUNTER_CONFIRM = Template(r"tpl1751509359498.png", record_pos=(-0.314, 0.801), resolution=(1080, 2400))
TPL_EXPAND_CONFIRM = Template(r"tpl1752045083897.png", record_pos=(0.001, 0.575), resolution=(1080, 2400))
TPL_FINAL_1 = Template(r"tpl1752050112906.png", record_pos=(-0.012, 0.564), resolution=(1080, 2400))
TPL_FINAL_2 = Template(r"tpl1752050149677.png", record_pos=(-0.423, -0.72), resolution=(1080, 2400))
TPL_FINAL_3 = Template(r"tpl1752050177621.png", record_pos=(0.006, 0.075), resolution=(1080, 2400))
TPL_FINAL_4 = Template(r"tpl1752050213493.png", record_pos=(-0.006, 0.986), resolution=(1080, 2400))
TPL_FINAL_5 = Template(r"tpl1752050235223.png", record_pos=(-0.005, 0.645), resolution=(1080, 2400))


# ============================================================
# Phase 1: 앱 실행 및 초기 설정
# ============================================================

def test_01_app_launch():
    """앱 실행 및 로딩 대기"""
    touch(TPL_APP_ICON)
    sleep(20.0)
    loaded = exists(TPL_ADS_CLOSE) or exists(TPL_OFFLINE_REWARD)
    assert loaded, "앱 로딩 실패 - 예상 화면 미출현"


def test_02_close_ads():
    """앱오픈 광고 닫기"""
    safe_exists(TPL_ADS_CLOSE, msg="앱오픈 광고 닫기")
    sleep(3.0)


def test_03_collect_offline_reward():
    """오프라인 보상 획득"""
    safe_exists(TPL_OFFLINE_REWARD, msg="오프라인 보상 획득")
    sleep(4.0)


# ============================================================
# Phase 2: 초반 설치 (돈더미 → 문 → 테이블 → 피자기계 → 카운터)
# ============================================================

def test_04_collect_money():
    """돈더미 수집"""
    result = navigate_to(
        TPL_SPOT_MONEY, direction="down_left",
        msg="돈더미 수집"
    )
    assert result, "돈더미 지점에 도달하지 못함"
    wait_for_animation(3.0)


def test_05_install_door():
    """문 설치"""
    result = navigate_to(
        TPL_SPOT_DOOR, direction="up_left",
        msg="문 설치"
    )
    assert result, "문 설치 지점에 도달하지 못함"
    wait_for_animation(5.0)


def test_06_install_table():
    """첫번째 테이블 설치"""
    result = navigate_to(
        TPL_SPOT_TABLE, direction="up_left",
        search_duration=2.0, approach_duration=1.5,
        msg="테이블 설치"
    )
    assert result, "테이블 설치 지점에 도달하지 못함"
    wait_for_animation(5.0)


def test_07_install_pizza_machine():
    """피자기계 설치"""
    result = navigate_to(
        TPL_SPOT_PIZZA_MACHINE, direction="up_left",
        max_search=20, search_duration=2.5,
        msg="피자기계 설치"
    )
    assert result, "피자기계 설치 지점에 도달하지 못함"
    wait_for_animation(5.0)


def test_08_install_counter():
    """카운터 설치"""
    result = navigate_to(
        TPL_SPOT_COUNTER, direction="down_right",
        msg="카운터 설치"
    )
    assert result, "카운터 설치 지점에 도달하지 못함"
    wait_for_animation(5.0)


# ============================================================
# Phase 3: 첫 영업 사이클 (피자 만들기 → 서빙 → 청소 → 쓰레기)
# ============================================================

def test_09_make_and_serve_pizza():
    """피자 제조 및 서빙"""
    # 피자 기계로 이동 (완성된 피자 픽업)
    found = move_until_appear(
        TPL_PIZZA_READY, direction="up_left",
        max_attempts=20, move_duration=2.0,
        msg="피자 완성 대기"
    )
    if found:
        navigate_to(TPL_PIZZA_READY, direction="up_left", msg="피자 픽업")
        wait_for_animation(2.0)

    # 카운터로 이동하여 판매
    result = navigate_to(
        TPL_SELL_COUNTER, direction="down_right",
        msg="카운터 판매"
    )
    wait_for_animation(8.0)


def test_10_clean_table():
    """테이블 청소"""
    found = move_until_appear(
        TPL_DIRTY_TABLE, direction="right",
        max_attempts=10, move_duration=1.5,
        msg="더러운 테이블 탐색"
    )
    if found:
        navigate_to(TPL_DIRTY_TABLE, direction="right", msg="테이블 청소")
        wait_for_animation(2.0)


def test_11_throw_trash():
    """쓰레기 버리기"""
    result = navigate_to(
        TPL_SPOT_TRASH, direction="up_right",
        msg="쓰레기통 이동"
    )
    wait_for_animation(2.0)


# ============================================================
# Phase 4: 확장 (두번째 테이블 → 메뉴 → 새 지역)
# ============================================================

def test_12_install_second_table():
    """두번째 테이블 설치"""
    result = navigate_to(
        TPL_SPOT_TABLE_2, direction="down_right",
        msg="두번째 테이블 설치"
    )
    assert result, "두번째 테이블 설치 지점 미도달"
    wait_for_animation(4.0)


def test_13_menu_navigation():
    """메뉴 UI 탐색"""
    result_1 = safe_touch(TPL_MENU_1, timeout=10, msg="메뉴 진입")
    assert result_1, "메뉴 버튼 미발견"

    result_2 = safe_touch(TPL_MENU_2, timeout=10, msg="메뉴 항목 선택")
    assert result_2, "메뉴 항목 미발견"

    safe_touch(TPL_MENU_3, timeout=10, msg="메뉴 확인")
    sleep(3.0)

    safe_touch(TPL_MENU_4, timeout=10, msg="메뉴 닫기")
    sleep(3.0)


def test_14_open_new_area():
    """새 지역 열기"""
    result = navigate_to(
        TPL_SPOT_NEW_AREA, direction="up_left",
        max_search=20, search_duration=2.5,
        msg="새 지역 열기"
    )
    assert result, "새 지역 설치 지점 미도달"
    wait_for_animation(5.0)


# ============================================================
# Phase 5: HR 사무실
# ============================================================

def test_15_enter_hr_office():
    """HR 사무실 진입 및 설정"""
    result = navigate_to(
        TPL_SPOT_HR_OFFICE, direction="up_right",
        msg="HR 사무실 이동"
    )
    assert result, "HR 사무실 미도달"
    sleep(2.0)

    result = safe_touch(TPL_HR_ENTER, timeout=10, msg="HR 사무실 진입")
    assert result, "HR 진입 버튼 미발견"

    safe_touch(TPL_HR_CONFIRM, timeout=10, msg="HR 설정 확인")
    wait_for_animation(6.0)


def test_16_exit_hr_office():
    """HR 사무실 나오기"""
    # HR 사무실 문을 찾아 나가기
    joystick_move("down_left", duration=3.0)
    sleep(2.0)
    joystick_move("down", duration=2.5)
    sleep(2.0)


# ============================================================
# Phase 6: 업그레이드 사무실
# ============================================================

def test_17_enter_upgrade_office():
    """업그레이드 사무실 진입"""
    result = navigate_to(
        TPL_SPOT_UPGRADE_OFFICE, direction="up_right",
        msg="업그레이드 사무실 이동"
    )
    assert result, "업그레이드 사무실 미도달"
    sleep(2.0)

    result_1 = safe_touch(TPL_UPGRADE_1, timeout=10, msg="업그레이드 메뉴 진입")
    assert result_1, "업그레이드 메뉴 미발견"

    result_2 = safe_touch(TPL_UPGRADE_2, timeout=10, msg="업그레이드 항목 선택")
    assert result_2, "업그레이드 항목 미발견"

    result_3 = safe_touch(TPL_UPGRADE_3, timeout=10, msg="업그레이드 확인")
    assert result_3, "업그레이드 확인 미발견"
    wait_for_animation(3.0)


def test_18_exit_upgrade_office():
    """업그레이드 사무실 나오기"""
    joystick_move("down_left", duration=3.0)
    sleep(2.0)
    joystick_move("down_left", duration=7.0)
    sleep(2.0)


def test_19_counter_upgrade():
    """카운터 업그레이드"""
    joystick_move("up_left", duration=2.0)
    sleep(2.0)

    result_1 = safe_touch(TPL_COUNTER_1, timeout=10, msg="카운터 업그레이드 1단계")
    assert result_1, "카운터 업그레이드 1단계 실패"

    safe_touch(TPL_COUNTER_2, timeout=10, msg="카운터 업그레이드 2단계")
    sleep(1.0)

    safe_touch(TPL_COUNTER_3, timeout=10, msg="카운터 업그레이드 3단계")
    sleep(2.0)

    safe_touch(TPL_COUNTER_CONFIRM, timeout=10, msg="카운터 업그레이드 확정")
    sleep(2.0)

    safe_touch(TPL_EXPAND_CONFIRM, timeout=10, msg="확장 확인")
    wait_for_animation(2.0)


# ============================================================
# Phase 7: 후반 확장 (구역 확장 → 테이블3 → 드라이브스루 → 패키지)
# ============================================================

def test_20_expand_area():
    """새로운 구역 확장"""
    joystick_move("right", duration=5.0)
    wait_for_animation(2.0)


def test_21_install_third_table():
    """세번째 테이블 설치"""
    result = navigate_to(
        TPL_SPOT_TABLE_3, direction="up_right",
        msg="세번째 테이블 설치"
    )
    assert result, "세번째 테이블 설치 미도달"
    wait_for_animation(2.0)


def test_22_setup_drive_thru():
    """드라이브 스루 설치"""
    result = navigate_to(
        TPL_SPOT_DRIVE_THRU, direction="up_left",
        max_search=20, search_duration=3.0,
        msg="드라이브 스루 설치"
    )
    assert result, "드라이브 스루 설치 미도달"
    wait_for_animation(3.0)


def test_23_install_package_table():
    """패키지 테이블 설치"""
    result = navigate_to(
        TPL_SPOT_PACKAGE_TABLE, direction="up",
        msg="패키지 테이블 설치"
    )
    assert result, "패키지 테이블 설치 미도달"
    wait_for_animation(2.0)


# ============================================================
# Phase 8: 피자 포장 및 판매 사이클
# ============================================================

def test_24_pizza_packaging_cycle():
    """피자 포장 및 드라이브스루 판매"""
    # 피자 픽업
    found = move_until_appear(
        TPL_PIZZA_READY, direction="down_right",
        max_attempts=15, move_duration=2.0,
        msg="피자 완성 대기"
    )
    if found:
        navigate_to(TPL_PIZZA_READY, direction="down_right", msg="피자 픽업")
        wait_for_animation(2.0)

    # 패키지 테이블로 이동
    navigate_to(
        TPL_SPOT_PACKAGE_TABLE, direction="up",
        msg="피자 포장"
    )
    wait_for_animation(3.0)

    # 판매 카운터로 이동
    navigate_to(
        TPL_SELL_COUNTER, direction="down",
        msg="포장 피자 판매"
    )
    wait_for_animation(2.0)


# ============================================================
# Phase 9: 후반 설치 (두번째 화로 → 네번째 테이블)
# ============================================================

def test_25_install_second_furnace():
    """두번째 화로 설치"""
    result = navigate_to(
        TPL_SPOT_FURNACE_2, direction="up_right",
        max_search=20, search_duration=3.0,
        msg="두번째 화로 설치"
    )
    assert result, "두번째 화로 설치 미도달"
    wait_for_animation(2.0)


def test_26_install_fourth_table():
    """네번째 테이블 설치"""
    result = navigate_to(
        TPL_SPOT_TABLE_4, direction="down_right",
        max_search=15, search_duration=2.0,
        msg="네번째 테이블 설치"
    )
    assert result, "네번째 테이블 설치 미도달"
    wait_for_animation(2.0)


# ============================================================
# Phase 10: 최종 메뉴 및 완료
# ============================================================

def test_27_final_menu():
    """최종 메뉴 UI 탐색"""
    result_1 = safe_touch(TPL_FINAL_1, timeout=10, msg="최종 메뉴 1단계")
    assert result_1, "최종 메뉴 1단계 미발견"

    result_2 = safe_touch(TPL_FINAL_2, timeout=10, msg="최종 메뉴 2단계")
    assert result_2, "최종 메뉴 2단계 미발견"

    result_3 = safe_touch(TPL_FINAL_3, timeout=10, msg="최종 메뉴 3단계")
    assert result_3, "최종 메뉴 3단계 미발견"

    result_4 = safe_touch(TPL_FINAL_4, timeout=10, msg="최종 메뉴 4단계")
    assert result_4, "최종 메뉴 4단계 미발견"

    result_5 = safe_touch(TPL_FINAL_5, timeout=10, msg="최종 메뉴 5단계")
    assert result_5, "최종 메뉴 5단계 미발견"


def test_28_verify_completion():
    """테스트 완료 검증"""
    print("=" * 50)
    print("🎉 Pizza Ready 전체 플로우 테스트 완료")
    print("=" * 50)
    # 최종 상태 스크린샷 저장
    snapshot(msg="테스트 완료 최종 상태")
