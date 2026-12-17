# 무선 Pan-Tilt 카메라
> 기울기 입력을 무선 모터 제어로 연결
ACADEMIC PROJECT · 2026

![전체 시스템 조작 시연](../../assets/wireless-pan-tilt-demo.jpg)

## 결과 및 성과
센서 기반 카메라 방향 제어, HDMI 로컬 영상 출력, 뒤집기 종료를 구현하고 서보 떨림 개선을 확인했습니다.

## 시연 영상

| 센서 입력·무선 제어·뒤집기 종료 조작 (53초) | 카메라 미동작 상황 시험 (29초) |
|---|---|
| [![전체 동작](demo/pan-tilt-demo.jpg)](demo/pan-tilt-demo.mp4) | [![카메라 미동작 상황](demo/pan-tilt-camera-off-test.jpg)](demo/pan-tilt-camera-off-test.mp4) |
| [MP4 열기](demo/pan-tilt-demo.mp4) | [MP4 열기](demo/pan-tilt-camera-off-test.mp4) |

정상 시연은 Sense HAT 상태 표시, 컨트롤러 조작, 로컬 HDMI 영상 및 뒤집기 종료 조작을 담았습니다. 카메라 미동작 영상은 별도의 상황 시험 기록으로, 자동 복구 성공이나 응답 지연의 정량 측정을 의미하지 않습니다. 일부 구간을 발췌하고 음성을 제거했습니다.

## 본인 기여
두 보드 연결, 센서 보정·UDP·PWM 제어 로직 적용, 실제 장비 반복 시험을 수행했습니다.

## 문제 정의 및 해결
센서 입력 방향과 모터 움직임의 불일치 및 떨림에 대응하여 5자세 보정, Dead Zone, Smoothing, 이동 후 PWM 중지 방식을 적용했습니다.

## 시스템 구성 (개념도)
```mermaid
flowchart LR
    N0["Sense HAT"] --> N1["보정 · 필터링"] --> N2["UDP 5005"] --> N3["서보 PWM"]
```

## 주요 기술 사양
| 항목 | 내용 |
|---|---|
| PAN / TILT | BCM 18 / 17 |
| PWM | 50Hz |
| 각도 범위 | 60–120° |
| Dead Zone / Smoothing | 0.12 / 0.3 |
| 송신 간격 | 100ms |
| 뒤집기 종료 | z ≤ -0.85, 5초 유지 (코드 설정) |
| 영상 | HDMI 로컬 출력 |

## 배운 점 및 개선 방향
센서 입력의 안정화와 통신·구동부 연동이 중요합니다. 각도 오차와 응답 지연의 정량 측정은 향후 과제입니다.

## 작성 근거 및 검증 범위
실제 송신부·수신부 코드 및 발표 자료 기반. 네트워크 주소를 공개용 예시로 치환했으며 하드웨어 재시험은 하지 않았습니다.

## 추가 제작 사진
![Sense HAT 송신부](../../assets/wireless-pan-tilt-controller.jpg)
![뒤집기 조작 장면](../../assets/wireless-pan-tilt-flip.jpg)

## 소스코드
[송신부](src/sensetest.py) · [수신부](src/pantilt.py)
공개용 주소 예시를 실제 보드 IP로 변경해야 합니다. 기존 장비에서 재실행하지 않았습니다.
