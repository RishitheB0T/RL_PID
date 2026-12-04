/* main_multi.c : all four trained agents on the STM32F407G-DISC1, switched live from the PC
 * -----------------------------------------------------------------------------
 * The board keeps CS1, CS2, CS3 and the inverted pendulum - each with its trained RL agent, its
 * best fixed PID and its process simulated on the chip - running in real time (hw_app.c).
 * The PC switches process, changes the setpoint, injects disturbances, swaps controllers and
 * reads every sample through the RAM block `hw_shared`, over the ST-LINK cable (SWD): no serial
 * port and no extra wiring. PC side: stm32/multi/bridge/bridge.py. See stm32/multi/README.md.
 *
 *   LEDs    PD12 green  = toggles with every sample of the active process
 *           PD13 orange = lit for 0.1 s after each command from the PC
 *           PD14 red    = the active process ran away (reset it from the page)
 *           PD15 blue   = the active process is inside its 2 % band
 *   Button  PA0 (blue USER button) = next process (CS1 -> CS2 -> CS3 -> pendulum -> CS1)
 * -----------------------------------------------------------------------------
 */
#include "stm32f4xx_hal.h"
#include "hw_app.h"

static void led(uint16_t pin, int on) { HAL_GPIO_WritePin(GPIOD, pin, on ? GPIO_PIN_SET : GPIO_PIN_RESET); }

static void fatal(void)
{
    for (;;) { HAL_GPIO_TogglePin(GPIOD, GPIO_PIN_14); HAL_Delay(100); }
}

static void clock_168mhz(void)                   /* 8 MHz crystal -> PLL -> 168 MHz */
{
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};
    __HAL_RCC_PWR_CLK_ENABLE();
    __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE1);
    osc.OscillatorType = RCC_OSCILLATORTYPE_HSE;
    osc.HSEState = RCC_HSE_ON;
    osc.PLL.PLLState = RCC_PLL_ON;
    osc.PLL.PLLSource = RCC_PLLSOURCE_HSE;
    osc.PLL.PLLM = 8;
    osc.PLL.PLLN = 336;
    osc.PLL.PLLP = RCC_PLLP_DIV2;
    osc.PLL.PLLQ = 7;
    if (HAL_RCC_OscConfig(&osc) != HAL_OK) fatal();
    clk.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    clk.AHBCLKDivider = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV4;
    clk.APB2CLKDivider = RCC_HCLK_DIV2;
    if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_5) != HAL_OK) fatal();
}

static void gpio_init(void)                      /* LEDs PD12-PD15, USER button PA0 */
{
    GPIO_InitTypeDef g = {0};
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOD_CLK_ENABLE();
    g.Pin = GPIO_PIN_12 | GPIO_PIN_13 | GPIO_PIN_14 | GPIO_PIN_15;
    g.Mode = GPIO_MODE_OUTPUT_PP;
    g.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOD, &g);
    g.Pin = GPIO_PIN_0;
    g.Mode = GPIO_MODE_INPUT;
    g.Pull = GPIO_NOPULL;                        /* the board has its own pull-down */
    HAL_GPIO_Init(GPIOA, &g);
}

static uint32_t dwt_cycles(void) { return DWT->CYCCNT; }

static void cycle_counter_init(void)             /* DWT cycle counter: timing of the network */
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

void SysTick_Handler(void) { HAL_IncTick(); }    /* 1 ms tick */

int main(void)
{
    uint32_t last_ack = 0, cmd_until = 0, pressed_at = 0;
    int button_was = 0;

    HAL_Init();
    gpio_init();
    clock_168mhz();
    cycle_counter_init();

    led(GPIO_PIN_13, 1);                         /* orange while the start-up step tests run */
    hw_app_init(HAL_RCC_GetSysClockFreq(), dwt_cycles);
    led(GPIO_PIN_13, 0);

    for (;;) {
        uint32_t now = HAL_GetTick();
        uint32_t a = hw_shared.active;
        int pressed;
        hw_app_poll(now);

        pressed = HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_0) == GPIO_PIN_SET;
        if (pressed && !button_was && now - pressed_at > 200u) { hw_app_next_process(); pressed_at = now; }
        button_was = pressed;

        if (hw_shared.ack_seq != last_ack) { last_ack = hw_shared.ack_seq; cmd_until = now + 100u; }
        led(GPIO_PIN_12, (int)(hw_sims[a].k & 1u));
        led(GPIO_PIN_13, (int32_t)(cmd_until - now) > 0);
        led(GPIO_PIN_14, hw_sims[a].ran_away);
        led(GPIO_PIN_15, !hw_sims[a].ran_away && hw_sims[a].main.metrics.s.inside);
    }
}
