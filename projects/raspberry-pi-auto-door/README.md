# Raspberry Pi 자동문
> 거리 감지와 자동 개폐를 하나의 흐름으로
PERSONAL ACADEMIC PROJECT

![초음파 센서 및 표시부 제작 시험](../../assets/raspberry-pi-auto-door-sensor.jpg)

## 결과 및 성과
접근 감지, 부저 경고, 문 개폐 및 OP/CL 상태 표시를 연동한 프로젝트 경험입니다.

## 본인 기여
GPIO 배선, 센서 입력, softPWM 구동 제어 및 개별 부품·전체 연동 시험을 수행했습니다.

## 문제 정의 및 해결
센서 입력과 여러 출력 장치를 하나의 제어 순서에 연결하고 systemd 자동 실행을 적용했습니다.

## 시스템 구성 (개념도)
```mermaid
flowchart LR
    N0["20cm 이내"] --> N1["경고 · OP"] --> N2["3초 유지"] --> N3["닫힘 · CL"]
```

## 주요 기술 사양
| 항목 | 내용 |
|---|---|
| 보드 | Raspberry Pi 4 |
| 센서 | HC-SR04 |
| 구동 | SG90 서보 |
| 표시 | 2자리 7-Segment |
| 입력 | 토글 스위치 |
| 환경 | C / wiringPi / softPWM |

## 배운 점 및 개선 방향
개별 입출력 장치를 확인한 뒤 전체 시스템을 검증하는 과정이 중요함을 배웠습니다.

## 작성 근거 및 검증 범위
회고와 실제 하드웨어 제작 사진 기반으로 재구성. 최종 원본 코드 및 완성품 영상 미확보. 핀 번호와 실측값은 기재하지 않음.

## 사진 및 시연 자료
![Raspberry Pi GPIO 배선](../../assets/raspberry-pi-auto-door-wiring.jpg)
