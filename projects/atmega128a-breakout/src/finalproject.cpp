#define F_CPU 1000000UL
#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/delay.h>
#include <stdlib.h>

/* ===== 세그먼트 비트 ===== */
#define SEG_A 0x01
#define SEG_B 0x02
#define SEG_C 0x04
#define SEG_D 0x08
#define SEG_E 0x10
#define SEG_F 0x20
#define SEG_G 0x40

#define BRICKS_ALL (SEG_A|SEG_B|SEG_C|SEG_D|SEG_E|SEG_F|SEG_G)

/* ===== 부저 핀 ===== */
#define BUZZER PB4

/* ===== 전역 ===== */
volatile uint8_t digit  = 0;
volatile uint8_t bricks = BRICKS_ALL;

volatile uint8_t ball_digit = 0;      // 0~3
volatile uint8_t ball_seg  = SEG_E;   // 현재 공 위치 세그먼트
volatile int8_t  ball_dir  = +1;      // +1: 위(벽돌 쪽), -1: 아래(패들 쪽)

volatile uint8_t paddle = SEG_B;      // B or C
volatile uint8_t came_from_line = 0;  // 0:왼쪽, 1:오른쪽
volatile uint8_t passed_g       = 0;  // G를 거쳤는지


/* 공 이동 속도(커질수록 느려짐) */
#define MOVE_TICKS   700

/* 패들 판정 속도(작을수록 빠름) */
#define JUDGE_TICKS  80

volatile uint16_t move_counter   = 0;   // 공 전체 이동 속도 관리
volatile uint16_t judge_counter  = 0;   // digit0에서 판정용 카운터

/* bottom_state
 *  0 : 바닥 아님 (일반 진행)
 *  1 : digit0 첫 도착 — A/D/E/F 중 하나를 표시한 상태 (아직 B/C 매핑 전)
 *  2 : digit0 B/C 상태 — 패들 판정 준비 완료, bottom_judge()가 판정
 */
volatile uint8_t  bottom_state   = 0;

/* ===== 벽돌 ===== */
uint8_t brick_order[7]   = {SEG_A, SEG_B, SEG_C, SEG_D, SEG_E, SEG_F, SEG_G};
uint8_t brick_index      = 0;
uint8_t first_break_done = 0;

/* ===== 랜덤 함수 ===== */
uint8_t rand2() { return rand() & 1; }
uint8_t rand4() { return rand() & 3; }

/* ===== 라인 판정 ===== */
uint8_t get_line(uint8_t seg)
{
    if (seg==SEG_A || seg==SEG_F || seg==SEG_B) return 0; // 왼쪽
    if (seg==SEG_D || seg==SEG_E || seg==SEG_C) return 1; // 오른쪽
    return 0;
}

/* ===== 다음 벽돌 ===== */
uint8_t next_brick(void)
{
    while (brick_index < 7)
    {
        uint8_t b = brick_order[brick_index++];
        if (bricks & b) return b;
    }
    return 0;
}

/* 첫 벽돌: A~D 중 랜덤 */
uint8_t random_first_brick()
{
    uint8_t list[4] = {SEG_A,SEG_B,SEG_C,SEG_D};
    uint8_t pick;
    do { pick = list[rand4()]; } while (!(bricks & pick));
    return pick;
}

/* ===== 부저 ===== */
void delay_us_var(uint16_t us){ while(us--) _delay_us(1); }

void tone(uint16_t p, uint16_t d_ms)
{
    uint32_t cycles = ((uint32_t)d_ms * 1000UL) / (p * 2UL);
    while (cycles--)
    {
        PORTB |= (1<<BUZZER); delay_us_var(p);
        PORTB &= ~(1<<BUZZER); delay_us_var(p);
    }
}

void break_sound()      { tone(900,  60); }
void paddle_hit_sound() { tone(2000, 30); }

void clear_sound()
{
    tone(1000,150); _delay_ms(80);
    tone(800,150);  _delay_ms(80);
    tone(600,200);
}

void gameover_sound()
{
    tone(600,200); _delay_ms(80);
    tone(800,200); _delay_ms(80);
    tone(1000,300);
}

/* ===== 스크롤 글자 ===== */
#define PAT_BLANK 0
#define PAT_C (SEG_A|SEG_F|SEG_E|SEG_D)
#define PAT_L (SEG_F|SEG_E|SEG_D)
#define PAT_E (SEG_A|SEG_F|SEG_E|SEG_D|SEG_G)
#define PAT_A (SEG_A|SEG_B|SEG_C|SEG_E|SEG_F|SEG_G)
#define PAT_R (SEG_A|SEG_E|SEG_F|SEG_C|SEG_G)
#define PAT_G (SEG_A|SEG_F|SEG_E|SEG_D|SEG_C|SEG_G)
#define PAT_M (SEG_A|SEG_C|SEG_E)
#define PAT_O (SEG_A|SEG_B|SEG_C|SEG_D|SEG_E|SEG_F)
#define PAT_V (SEG_B|SEG_C|SEG_D|SEG_E)

void display_4(uint8_t d3,uint8_t d2,uint8_t d1,uint8_t d0,uint16_t steps)
{
    for(uint16_t i=0;i<steps;i++)
    {
        PORTG=1<<3; PORTC=d3; _delay_ms(2);
        PORTG=1<<2; PORTC=d2; _delay_ms(2);
        PORTG=1<<1; PORTC=d1; _delay_ms(2);
        PORTG=1<<0; PORTC=d0; _delay_ms(2);
    }
}

void scroll_word(const uint8_t *l,uint8_t len)
{
    for(uint8_t s=0;s<len+3;s++)
    {
        uint8_t d3=(s   <len)?l[s]   :0;
        uint8_t d2=(s+1 <len)?l[s+1] :0;
        uint8_t d1=(s+2 <len)?l[s+2] :0;
        uint8_t d0=(s+3 <len)?l[s+3] :0;
        display_4(d3,d2,d1,d0,1200);
    }
}

void show_clear_scroll()
{
    const uint8_t t[5]={PAT_C,PAT_L,PAT_E,PAT_A,PAT_R};
    scroll_word(t,5);
}

void show_gameover_scroll()
{
    const uint8_t g[4]={PAT_G,PAT_A,PAT_M,PAT_E};
    const uint8_t o[4]={PAT_O,PAT_V,PAT_E,PAT_R};
    scroll_word(g,4);
    _delay_ms(300);
    scroll_word(o,4);
}

/* ===== 디스플레이 ISR ===== */
ISR(TIMER0_OVF_vect)
{
    PORTG = (1<<digit);

    if (digit==3)                   PORTC = bricks;
    else if (digit==0)              PORTC = paddle | ((ball_digit==0)?ball_seg:0);
    else if (digit==ball_digit)     PORTC = ball_seg;
    else                            PORTC = 0;

    digit = (digit+1)%4;
    TCNT0 = 0;
}

/* ===== 바닥(패들) 판정 — 이동과 분리 ===== */
void bottom_judge(void)
{
    // B/C 상태(최종 매핑 완료)에서만 판정
    if (bottom_state != 2) return;

    judge_counter++;
    if (judge_counter < JUDGE_TICKS) return;

    judge_counter = 0;
    bottom_state  = 0;   // 한 번만 판정

    if ((ball_seg == SEG_B && paddle == SEG_B) ||
        (ball_seg == SEG_C && paddle == SEG_C))
    {
        // 패들에 맞음 → 위로 반사
        paddle_hit_sound();
        ball_dir = +1;
    }
    else
    {
        // 미스 → 게임오버
        cli();
        bricks = 0;
        gameover_sound();
        show_gameover_scroll();
        while(1);
    }
}

/* ===== 공 이동 ===== */
void update_ball(void)
{
    uint8_t line = get_line(ball_seg);

    /* 바닥에서 정지 상태일 때: bottom_state 처리 우선 */
    if (bottom_state != 0)
    {
        // Phase 1: digit0에서 A/D/E/F 보여준 상태 → B/C로 매핑
        if (bottom_state == 1)
        {
            // 현재 ball_seg는 A/D/E/F 중 하나라고 가정
            if (ball_seg == SEG_A || ball_seg == SEG_F)
                ball_seg = SEG_B;   // 왼쪽 → B
            else
                ball_seg = SEG_C;   // 오른쪽 → C

            bottom_state = 2;       // 이제 판정 준비 완료
        }

        // bottom_state == 2 인 경우에는 그냥 display만, 이동은 멈춤
        return;
    }

    /* === 1. 자리 이동 === */
    if (ball_dir > 0)
    {
        if (ball_digit < 3) ball_digit++;   // 위로
    }
    else
    {
        if (ball_digit > 0) ball_digit--;   // 아래로
    }

    /* === 2. digit3: 벽돌 === */
    if (ball_digit == 3)
    {
        uint8_t r;

        if (!first_break_done)
        {
            r = random_first_brick();
            first_break_done = 1;
        }
        else
        {
            r = next_brick();
        }

        if (r) bricks &= ~r;
        break_sound();

        if (bricks == 0)
        {
            cli();
            clear_sound();
            show_clear_scroll();
            while(1);
        }

        ball_dir = -1;    // 아래로 반사
        return;
    }

    /* === 3. digit2: A / D 정렬 === */
    if (ball_digit == 2)
    {
        ball_seg = (line==0)? SEG_A : SEG_D;
        return;
    }

    /* === 4. digit1 === */
  if (ball_digit == 1)
  {
	  if (ball_dir < 0)   // 내려가는 중
	  {
		  came_from_line = get_line(ball_seg); // 🔴 어디서 왔는지 저장

		  if (came_from_line == 0)
		  ball_seg = rand2()? SEG_E : SEG_G;
		  else
		  ball_seg = rand2()? SEG_F : SEG_G;

		  passed_g = (ball_seg == SEG_G);   // ✅ G를 갔는지 기록
	  }
	  else
	  {
		  // 올라갈 때는 기존 그대로
		  ball_seg = (line==0)? SEG_E : SEG_F;
	  }
	  return;
  }


    /* === 5. digit0: 패들 라인 === */
    if (ball_digit == 0)
    {
	    if (ball_dir > 0) return;

	    /* ===== digit0 도착 ===== */

	    if (!passed_g)
	    {
		    /* ✅ G 안 거쳤을 때: 랜덤 A/D/E/F (세븐시그먼트의 한계인 팅겼을 때의 각도를 그나마 램덤으로 표현)*/
		    uint8_t f[4] = {SEG_A, SEG_D, SEG_E, SEG_F};
		    ball_seg = f[rand4()];
	    }
	    else
	    {
		    /* ✅ G 거쳤을 때: 방향 기반 반사 */
		    if (came_from_line == 0)
		    {
			    /* 왼쪽에서 내려옴 → D 또는 E */
			    ball_seg = rand2()? SEG_D : SEG_E;
		    }
		    else
		    {
			    /* 오른쪽에서 내려옴 → A 또는 F */
			    ball_seg = rand2()? SEG_A : SEG_F;
		    }
	    }

	    /* === 다음 프레임에서 B/C 매핑 준비 === */
	    bottom_state  = 1;
	    judge_counter = 0;
	    passed_g      = 0;   // 사용 완료
	    return;
    }
}

/* ===== 메인 ===== */
int main(void)
{
    /* 포트 설정 */
    DDRC = 0xFF;          // 세그먼트
    DDRG = 0x0F;          // 자리 선택
    DDRB |= (1<<BUZZER);  // 부저

    DDRE &= ~((1<<PE4)|(1<<PE5)); // 스위치
    PORTE |=  (1<<PE4)|(1<<PE5);  // 풀업

    /* 초기값 */
    bricks      = BRICKS_ALL;
    ball_digit  = 0;
    ball_seg    = SEG_E;
    ball_dir    = +1;
    brick_index = 0;
    first_break_done = 0;

    bottom_state  = 0;
    move_counter  = 0;
    judge_counter = 0;
    paddle        = SEG_B;

    /* Timer0 설정 (디스플레이) */
    TCCR0 = (1<<CS02)|(1<<CS00);  // 프리스케일러 1024
    TIMSK = (1<<TOIE0);
    sei();

    /* 랜덤 시드 */
    srand(TCNT0 + (PINE<<1));

    while(1)
    {
        /* 패들 조작 (왼쪽 B / 오른쪽 C) */
        if (!(PINE & (1<<PE4))) paddle = SEG_B;
        if (!(PINE & (1<<PE5))) paddle = SEG_C;

        _delay_ms(10);

        /* 공 이동 속도 관리 */
        move_counter++;
        if (move_counter >= MOVE_TICKS)
        {
            update_ball();
            move_counter = 0;
        }

        /* digit0 에서 패들 판정은 더 자주 실행 */
        bottom_judge();
    }
}
