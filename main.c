/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdio.h>
#include <string.h>
#include "ssd1306.h"
#include "ssd1306_fonts.h"
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
#define DLUGOSC_RAMKI 5
#define CZAS_NA_RESZTE_RAMKI 50
#define CZAS_NA_POMIAR_ADC 10
#define PROG_ZASILANIA_PLYTKI 3102
#define NAJWIEKSZA_CYFRA 9
#define MASKA_WYJSC 0x07FFU

#define STAN_CZEKAM_NA_DANE 0
#define STAN_ROZPOZNANO 1
#define STAN_ZLA_RAMKA 2
#define STAN_BRAK_ZASILANIA 3

#define WIERSZ_NAGLOWKA 3
#define WIERSZ_KOMENTARZA 28
#define DLUGOSC_KOMENTARZA 100
#define KROK_PRZESUWU 4
#define CZAS_KROKU_PRZESUWU 40
#define CZAS_DRGANIA_PRZYCISKU 50
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
ADC_HandleTypeDef hadc1;

SPI_HandleTypeDef hspi1;

UART_HandleTypeDef huart2;

/* USER CODE BEGIN PV */
uint8_t ramka[DLUGOSC_RAMKI];
uint8_t zapamietana_ramka[DLUGOSC_RAMKI];
uint8_t ramka_zapamietana = 0;
uint8_t ostatnia_ramka_zla = 0;
uint8_t ekran_nieaktualny = 0;
uint16_t wartosc_wyjsc = 0;
int poprzedni_stan = STAN_CZEKAM_NA_DANE;

uint8_t odebrany_bajt;
volatile uint8_t bufor_odbioru[DLUGOSC_RAMKI];
volatile uint8_t liczba_odebranych_bajtow = 0;
volatile uint32_t czas_pierwszego_bajtu = 0;

char tekst_komentarza[DLUGOSC_KOMENTARZA] = "";
int polozenie_komentarza = 0;
uint32_t czas_ostatniego_przesuwu = 0;

GPIO_PinState poprzedni_stan_przycisku = GPIO_PIN_SET;
uint32_t czas_zmiany_przycisku = 0;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_ADC1_Init(void);
static void MX_SPI1_Init(void);
static void MX_USART2_UART_Init(void);
/* USER CODE BEGIN PFP */
static uint8_t plytka_zasilona(void);
static uint8_t znak_poprawny(uint8_t znak);
static uint8_t ramka_poprawna(uint8_t *ramka);
static uint16_t policz_wyjscia(uint8_t *ramka);
static void ustaw_wyjscia(uint16_t wartosc);
static void wyzeruj_wyjscia(void);
static int wybierz_stan(uint8_t zasilona);
static void narysuj_znak(int x, int y, char znak, SSD1306_Font_t czcionka);
static void narysuj_komentarz(void);
static void pokaz_na_ekranie(int stan);
static uint8_t odbierz_ramke(void);
static void obsluz_ramke(void);
static uint8_t przycisk_nacisniety(void);
static void zacznij_od_nowa(void);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_ADC1_Init();
  MX_SPI1_Init();
  MX_USART2_UART_Init();
  /* USER CODE BEGIN 2 */

  wyzeruj_wyjscia();
  HAL_ADCEx_Calibration_Start(&hadc1, ADC_SINGLE_ENDED);
  ssd1306_Init();
  pokaz_na_ekranie(STAN_CZEKAM_NA_DANE);

  HAL_NVIC_SetPriority(USART2_IRQn, 0, 0);
  HAL_NVIC_EnableIRQ(USART2_IRQn);
  HAL_UART_Receive_IT(&huart2, &odebrany_bajt, 1);

  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */

	    uint8_t zasilona = plytka_zasilona();

	    if (zasilona)
	    {
	      ustaw_wyjscia(wartosc_wyjsc);
	    }
	    else
	    {
	      wyzeruj_wyjscia();
	    }

	    if (odbierz_ramke())
	    {
	      obsluz_ramke();
	    }

	    if (przycisk_nacisniety())
	    {
	      zacznij_od_nowa();
	    }

	    int stan = wybierz_stan(zasilona);
	    uint8_t pora_przesunac = ramka_zapamietana &&
	        HAL_GetTick() - czas_ostatniego_przesuwu >= CZAS_KROKU_PRZESUWU;

	    if (stan != poprzedni_stan || ekran_nieaktualny || pora_przesunac)
	    {
	      if (pora_przesunac)
	      {
	        int szerokosc_tekstu = strlen(tekst_komentarza) * Font_16x26.width;
	        polozenie_komentarza -= KROK_PRZESUWU;
	        if (polozenie_komentarza < -szerokosc_tekstu)
	        {
	          polozenie_komentarza = SSD1306_WIDTH;
	        }
	        czas_ostatniego_przesuwu = HAL_GetTick();
	      }
	      pokaz_na_ekranie(stan);
	      poprzedni_stan = stan;
	      ekran_nieaktualny = 0;
	    }
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  if (HAL_PWREx_ControlVoltageScaling(PWR_REGULATOR_VOLTAGE_SCALE1) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_MSI;
  RCC_OscInitStruct.MSIState = RCC_MSI_ON;
  RCC_OscInitStruct.MSICalibrationValue = 0;
  RCC_OscInitStruct.MSIClockRange = RCC_MSIRANGE_6;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_NONE;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_MSI;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV1;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_0) != HAL_OK)
  {
    Error_Handler();
  }
}

/**
  * @brief ADC1 Initialization Function
  * @param None
  * @retval None
  */
static void MX_ADC1_Init(void)
{

  /* USER CODE BEGIN ADC1_Init 0 */

  /* USER CODE END ADC1_Init 0 */

  ADC_MultiModeTypeDef multimode = {0};
  ADC_ChannelConfTypeDef sConfig = {0};

  /* USER CODE BEGIN ADC1_Init 1 */

  /* USER CODE END ADC1_Init 1 */

  /** Common config
  */
  hadc1.Instance = ADC1;
  hadc1.Init.ClockPrescaler = ADC_CLOCK_ASYNC_DIV1;
  hadc1.Init.Resolution = ADC_RESOLUTION_12B;
  hadc1.Init.DataAlign = ADC_DATAALIGN_RIGHT;
  hadc1.Init.ScanConvMode = ADC_SCAN_DISABLE;
  hadc1.Init.EOCSelection = ADC_EOC_SINGLE_CONV;
  hadc1.Init.LowPowerAutoWait = DISABLE;
  hadc1.Init.ContinuousConvMode = DISABLE;
  hadc1.Init.NbrOfConversion = 1;
  hadc1.Init.DiscontinuousConvMode = DISABLE;
  hadc1.Init.ExternalTrigConv = ADC_SOFTWARE_START;
  hadc1.Init.ExternalTrigConvEdge = ADC_EXTERNALTRIGCONVEDGE_NONE;
  hadc1.Init.DMAContinuousRequests = DISABLE;
  hadc1.Init.Overrun = ADC_OVR_DATA_PRESERVED;
  hadc1.Init.OversamplingMode = DISABLE;
  if (HAL_ADC_Init(&hadc1) != HAL_OK)
  {
    Error_Handler();
  }

  /** Configure the ADC multi-mode
  */
  multimode.Mode = ADC_MODE_INDEPENDENT;
  if (HAL_ADCEx_MultiModeConfigChannel(&hadc1, &multimode) != HAL_OK)
  {
    Error_Handler();
  }

  /** Configure Regular Channel
  */
  sConfig.Channel = ADC_CHANNEL_5;
  sConfig.Rank = ADC_REGULAR_RANK_1;
  sConfig.SamplingTime = ADC_SAMPLETIME_47CYCLES_5;
  sConfig.SingleDiff = ADC_SINGLE_ENDED;
  sConfig.OffsetNumber = ADC_OFFSET_NONE;
  sConfig.Offset = 0;
  if (HAL_ADC_ConfigChannel(&hadc1, &sConfig) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN ADC1_Init 2 */

  /* USER CODE END ADC1_Init 2 */

}

/**
  * @brief SPI1 Initialization Function
  * @param None
  * @retval None
  */
static void MX_SPI1_Init(void)
{

  /* USER CODE BEGIN SPI1_Init 0 */

  /* USER CODE END SPI1_Init 0 */

  /* USER CODE BEGIN SPI1_Init 1 */

  /* USER CODE END SPI1_Init 1 */
  /* SPI1 parameter configuration*/
  hspi1.Instance = SPI1;
  hspi1.Init.Mode = SPI_MODE_MASTER;
  hspi1.Init.Direction = SPI_DIRECTION_2LINES;
  hspi1.Init.DataSize = SPI_DATASIZE_8BIT;
  hspi1.Init.CLKPolarity = SPI_POLARITY_LOW;
  hspi1.Init.CLKPhase = SPI_PHASE_1EDGE;
  hspi1.Init.NSS = SPI_NSS_SOFT;
  hspi1.Init.BaudRatePrescaler = SPI_BAUDRATEPRESCALER_2;
  hspi1.Init.FirstBit = SPI_FIRSTBIT_MSB;
  hspi1.Init.TIMode = SPI_TIMODE_DISABLE;
  hspi1.Init.CRCCalculation = SPI_CRCCALCULATION_DISABLE;
  hspi1.Init.CRCPolynomial = 7;
  hspi1.Init.CRCLength = SPI_CRC_LENGTH_DATASIZE;
  hspi1.Init.NSSPMode = SPI_NSS_PULSE_ENABLE;
  if (HAL_SPI_Init(&hspi1) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN SPI1_Init 2 */

  /* USER CODE END SPI1_Init 2 */

}

/**
  * @brief USART2 Initialization Function
  * @param None
  * @retval None
  */
static void MX_USART2_UART_Init(void)
{

  /* USER CODE BEGIN USART2_Init 0 */

  /* USER CODE END USART2_Init 0 */

  /* USER CODE BEGIN USART2_Init 1 */

  /* USER CODE END USART2_Init 1 */
  huart2.Instance = USART2;
  huart2.Init.BaudRate = 9600;
  huart2.Init.WordLength = UART_WORDLENGTH_8B;
  huart2.Init.StopBits = UART_STOPBITS_1;
  huart2.Init.Parity = UART_PARITY_NONE;
  huart2.Init.Mode = UART_MODE_TX_RX;
  huart2.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart2.Init.OverSampling = UART_OVERSAMPLING_16;
  huart2.Init.OneBitSampling = UART_ONE_BIT_SAMPLE_DISABLE;
  huart2.AdvancedInit.AdvFeatureInit = UART_ADVFEATURE_NO_INIT;
  if (HAL_UART_Init(&huart2) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN USART2_Init 2 */

  /* USER CODE END USART2_Init 2 */

}

/**
  * @brief GPIO Initialization Function
  * @param None
  * @retval None
  */
static void MX_GPIO_Init(void)
{
  GPIO_InitTypeDef GPIO_InitStruct = {0};
  /* USER CODE BEGIN MX_GPIO_Init_1 */

  /* USER CODE END MX_GPIO_Init_1 */

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOC_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0|GPIO_PIN_1|GPIO_PIN_2|GPIO_PIN_3
                          |GPIO_PIN_4|GPIO_PIN_5|GPIO_PIN_6|GPIO_PIN_7
                          |GPIO_PIN_8|GPIO_PIN_9|GPIO_PIN_10, GPIO_PIN_RESET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_8|GPIO_PIN_9, GPIO_PIN_RESET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOB, GPIO_PIN_6, GPIO_PIN_SET);

  /*Configure GPIO pins : PC0 PC1 PC2 PC3
                           PC4 PC5 PC6 PC7
                           PC8 PC9 PC10 */
  GPIO_InitStruct.Pin = GPIO_PIN_0|GPIO_PIN_1|GPIO_PIN_2|GPIO_PIN_3
                          |GPIO_PIN_4|GPIO_PIN_5|GPIO_PIN_6|GPIO_PIN_7
                          |GPIO_PIN_8|GPIO_PIN_9|GPIO_PIN_10;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOC, &GPIO_InitStruct);

  /*Configure GPIO pins : PA8 PA9 */
  GPIO_InitStruct.Pin = GPIO_PIN_8|GPIO_PIN_9;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

  /*Configure GPIO pin : PB6 */
  GPIO_InitStruct.Pin = GPIO_PIN_6;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOB, &GPIO_InitStruct);

  /* USER CODE BEGIN MX_GPIO_Init_2 */

  GPIO_InitStruct.Pin = GPIO_PIN_13;
  GPIO_InitStruct.Mode = GPIO_MODE_INPUT;
  GPIO_InitStruct.Pull = GPIO_PULLUP;
  HAL_GPIO_Init(GPIOC, &GPIO_InitStruct);

  /* USER CODE END MX_GPIO_Init_2 */
}

/* USER CODE BEGIN 4 */

void USART2_IRQHandler(void)
{
  HAL_UART_IRQHandler(&huart2);
}

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart)
{
  if (huart->Instance == USART2)
  {
    if (liczba_odebranych_bajtow == 0)
    {
      czas_pierwszego_bajtu = HAL_GetTick();
    }
    if (liczba_odebranych_bajtow < DLUGOSC_RAMKI)
    {
      bufor_odbioru[liczba_odebranych_bajtow] = odebrany_bajt;
      liczba_odebranych_bajtow++;
    }
    HAL_UART_Receive_IT(&huart2, &odebrany_bajt, 1);
  }
}

void HAL_UART_ErrorCallback(UART_HandleTypeDef *huart)
{
  if (huart->Instance == USART2)
  {
    HAL_UART_Receive_IT(&huart2, &odebrany_bajt, 1);
  }
}

static uint8_t odbierz_ramke(void)
{
  uint8_t ramka_gotowa = 0;

  __disable_irq();
  if (liczba_odebranych_bajtow == DLUGOSC_RAMKI)
  {
    for (int i = 0; i < DLUGOSC_RAMKI; i++)
    {
      ramka[i] = bufor_odbioru[i];
    }
    liczba_odebranych_bajtow = 0;
    ramka_gotowa = 1;
  }
  else if (liczba_odebranych_bajtow > 0 &&
           HAL_GetTick() - czas_pierwszego_bajtu > CZAS_NA_RESZTE_RAMKI)
  {
    liczba_odebranych_bajtow = 0;
  }
  __enable_irq();

  return ramka_gotowa;
}

static void obsluz_ramke(void)
{
  if (ramka_poprawna(ramka))
  {
    memcpy(zapamietana_ramka, ramka, DLUGOSC_RAMKI);
    ramka_zapamietana = 1;
    ostatnia_ramka_zla = 0;
    wartosc_wyjsc = policz_wyjscia(ramka);
    polozenie_komentarza = SSD1306_WIDTH;
  }
  else
  {
    ostatnia_ramka_zla = 1;
  }
  ekran_nieaktualny = 1;
}

static uint8_t przycisk_nacisniety(void)
{
  GPIO_PinState stan_przycisku = HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_13);
  uint8_t nacisniety = 0;

  if (stan_przycisku != poprzedni_stan_przycisku &&
      HAL_GetTick() - czas_zmiany_przycisku > CZAS_DRGANIA_PRZYCISKU)
  {
    czas_zmiany_przycisku = HAL_GetTick();
    poprzedni_stan_przycisku = stan_przycisku;
    if (stan_przycisku == GPIO_PIN_RESET)
    {
      nacisniety = 1;
    }
  }

  return nacisniety;
}

static void zacznij_od_nowa(void)
{
  wartosc_wyjsc = 0;
  wyzeruj_wyjscia();
  ramka_zapamietana = 0;
  ostatnia_ramka_zla = 0;
  tekst_komentarza[0] = '\0';
  ssd1306_Init();
  ekran_nieaktualny = 1;
}

static uint8_t plytka_zasilona(void)
{
  uint32_t pomiar = 0;

  HAL_ADC_Start(&hadc1);
  if (HAL_ADC_PollForConversion(&hadc1, CZAS_NA_POMIAR_ADC) == HAL_OK)
  {
    pomiar = HAL_ADC_GetValue(&hadc1);
  }
  HAL_ADC_Stop(&hadc1);

  return pomiar >= PROG_ZASILANIA_PLYTKI;
}

static uint8_t znak_poprawny(uint8_t znak)
{
  return znak == '+' || znak == '-';
}

static uint8_t ramka_poprawna(uint8_t *ramka)
{
  if (!znak_poprawny(ramka[0]))
  {
    return 0;
  }
  if (ramka[1] > NAJWIEKSZA_CYFRA)
  {
    return 0;
  }
  if (!znak_poprawny(ramka[2]))
  {
    return 0;
  }
  if (!znak_poprawny(ramka[3]))
  {
    return 0;
  }
  if (ramka[4] > NAJWIEKSZA_CYFRA)
  {
    return 0;
  }
  return 1;
}

static uint16_t policz_wyjscia(uint8_t *ramka)
{
  uint8_t znak_a = ramka[0];
  uint8_t cyfra_a = ramka[1];
  uint8_t dzialanie = ramka[2];
  uint8_t znak_b = ramka[3];
  uint8_t cyfra_b = ramka[4];
  uint16_t sumator_a;
  uint16_t sumator_b;
  uint16_t m;
  uint16_t minus = 0;
  uint8_t minus_przed_zerem = 0;
  uint8_t zamieniono = 0;

  if (cyfra_a == 0)
  {
    if (znak_a == '-')
    {
      minus_przed_zerem = 1;
    }
    znak_a = '+';
  }
  if (cyfra_b == 0)
  {
    if (znak_b == '-')
    {
      minus_przed_zerem = 1;
    }
    znak_b = '+';
  }

  if (dzialanie == '-')
  {
    if (znak_b == '+')
    {
      znak_b = '-';
    }
    else
    {
      znak_b = '+';
    }
  }

  if (znak_a == znak_b)
  {
    sumator_a = cyfra_a;
    sumator_b = cyfra_b;
    m = 0;
    if (znak_a == '-')
    {
      minus = 1;
    }
  }
  else
  {
    m = 1;
    if (znak_a == '+')
    {
      sumator_a = cyfra_a;
      sumator_b = cyfra_b;
    }
    else
    {
      sumator_a = cyfra_b;
      sumator_b = cyfra_a;
    }

    if (sumator_b > sumator_a)
    {
      uint16_t zamiana = sumator_a;
      sumator_a = sumator_b;
      sumator_b = zamiana;
      minus = 1;
      zamieniono = 1;
    }

    sumator_b = (~sumator_b) & 0x0F;
  }

  tekst_komentarza[0] = '\0';
  if (minus_przed_zerem)
  {
    strcat(tekst_komentarza, "-0 to 0.  ");
  }
  if (m == 0)
  {
    strcat(tekst_komentarza, "Dodajemy A i B");
    if (minus)
    {
      strcat(tekst_komentarza, ", wynik ujemny");
    }
  }
  else
  {
    if (zamieniono)
    {
      strcat(tekst_komentarza, "Zamiana A i B, wynik ujemny.  ");
    }
    strcat(tekst_komentarza, "Odejmowanie: B odwrocone, plus 1");
  }

  uint16_t nm = 1 - m;

  return sumator_a | (sumator_b << 4) | (m << 8) | (nm << 9) | (minus << 10);
}

static void ustaw_wyjscia(uint16_t wartosc)
{
  uint32_t bity_do_ustawienia = wartosc & MASKA_WYJSC;
  uint32_t bity_do_wyzerowania = (~wartosc) & MASKA_WYJSC;

  GPIOC->BSRR = (bity_do_wyzerowania << 16) | bity_do_ustawienia;
}

static void wyzeruj_wyjscia(void)
{
  GPIOC->BSRR = MASKA_WYJSC << 16;
}

static int wybierz_stan(uint8_t zasilona)
{
  if (!zasilona)
  {
    return STAN_BRAK_ZASILANIA;
  }
  if (ostatnia_ramka_zla)
  {
    return STAN_ZLA_RAMKA;
  }
  if (ramka_zapamietana)
  {
    return STAN_ROZPOZNANO;
  }
  return STAN_CZEKAM_NA_DANE;
}

static void narysuj_znak(int x, int y, char znak, SSD1306_Font_t czcionka)
{
  if (znak < 32 || znak > 126)
  {
    return;
  }

  for (int wiersz = 0; wiersz < czcionka.height; wiersz++)
  {
    uint16_t bity_wiersza = czcionka.data[(znak - 32) * czcionka.height + wiersz];
    for (int kolumna = 0; kolumna < czcionka.width; kolumna++)
    {
      int piksel_x = x + kolumna;
      if ((bity_wiersza << kolumna) & 0x8000 && piksel_x >= 0 && piksel_x < SSD1306_WIDTH)
      {
        ssd1306_DrawPixel((uint8_t)piksel_x, (uint8_t)(y + wiersz), White);
      }
    }
  }
}

static void narysuj_komentarz(void)
{
  int x = polozenie_komentarza;

  for (int i = 0; tekst_komentarza[i] != '\0'; i++)
  {
    if (x > -Font_16x26.width && x < SSD1306_WIDTH)
    {
      narysuj_znak(x, WIERSZ_KOMENTARZA, tekst_komentarza[i], Font_16x26);
    }
    x += Font_16x26.width;
  }
}

static void pokaz_na_ekranie(int stan)
{
  ssd1306_Fill(Black);
  ssd1306_SetCursor(0, WIERSZ_NAGLOWKA);

  if (stan == STAN_BRAK_ZASILANIA)
  {
    ssd1306_WriteString("Brak zasilania", Font_7x10, White);
  }
  else if (stan == STAN_ZLA_RAMKA)
  {
    ssd1306_WriteString("Zla ramka", Font_7x10, White);
  }
  else if (stan == STAN_ROZPOZNANO)
  {
    ssd1306_WriteString("Rozpoznano:", Font_7x10, White);
  }
  else
  {
    ssd1306_WriteString("Czekam na dane", Font_7x10, White);
  }

  if (ramka_zapamietana)
  {
    narysuj_komentarz();
  }

  ssd1306_UpdateScreen();
}
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
