# ATmega128A 벽돌깨기
> 타이머 인터럽트로 표시 갱신을 분리
PERSONAL ACADEMIC PROJECT

![실제 개발 보드](../../assets/atmega128a-breakout-board.jpg)

## 결과 및 성과
공 이동, 벽돌 제거, 패들 판정 및 CLEAR/GAME OVER를 구현했습니다. 발표 자료의 시험 7개 항목은 정상으로 기록되었습니다.

## 시연 영상

[![ATmega128A 보드와 게임 시연](demo/breakout-demo.jpg)](demo/breakout-demo.mp4)

[MP4 게임 시연 열기 (1분 5초)](demo/breakout-demo.mp4)

보드 및 표시부, 스위치 입력과 게임 동작, 종료 표시 장면을 발췌한 영상입니다. 서로 떨어진 구간을 편집한 자료이며 한 번의 연속 플레이 기록은 아닙니다. 음성을 제거했으므로 부저 소리 자체는 이 영상에서 확인할 수 없습니다. 점수·레벨·다음 스테이지 전환은 구현 범위에 포함되지 않습니다.

## 본인 기여
Delay 기반 표시 문제를 확인하고 Timer0 인터럽트 적용 방향을 선정했습니다. 생성형 AI의 도움을 받아 코드를 수정한 후 보드에서 검증했습니다.

## 문제 정의 및 해결
Timer0 Overflow ISR에서 4자리 표시를 순차 갱신하고 메인 루프에서 입력 및 게임 로직을 처리하도록 구성했습니다. Delay는 일부 유지됩니다.

## 시스템 구성 (개념도)
```mermaid
flowchart LR
    N0["Timer0 ISR"] --> N1["PORTG 자리 선택"] --> N2["PORTC 표시"]
    N3["메인 게임 로직"] --> N4["공 · 패들 · 벽돌 상태"] --> N0
```

## 주요 기술 사양
| 항목 | 내용 |
|---|---|
| 세그먼트 | PORTC |
| DIGIT | PG0–PG3 |
| 스위치 | PE4 / PE5 (내부 풀업) |
| 부저 | PB4 |
| Timer0 | Overflow ISR |
| 분주비 | 128 (레지스터 기준; 원본 주석 1024와 다름) |

## 배운 점 및 개선 방향
MCU의 실행 타이밍 관리와 반복 시험의 중요성을 이해했습니다. 점수·레벨·다음 스테이지 전환은 미구현입니다.

## 작성 근거 및 검증 범위
실제 finalproject.cpp 및 발표 자료 기반. 보드 실제 클럭·표시 주기는 실측하지 않았습니다. 원본 코드 주석은 유지하고 문서에 차이를 설명합니다.

## 추가 제작 사진
![스위치 조작 및 표시 시험](../../assets/atmega128a-breakout-test.jpg)

## 소스코드
[finalproject.cpp](src/finalproject.cpp)
Atmel Studio 6.2 / ATmega128A 기반 수업 코드. 실제 보드 환경에서 재빌드하지 않았습니다.
