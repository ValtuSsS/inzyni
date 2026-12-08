#ifndef __SSD1306_CONF_H__
#define __SSD1306_CONF_H__

#define STM32L4

#define SSD1306_USE_SPI

#define SSD1306_SPI_PORT        hspi1
#define SSD1306_CS_Port         GPIOB
#define SSD1306_CS_Pin          GPIO_PIN_6
#define SSD1306_DC_Port         GPIOA
#define SSD1306_DC_Pin          GPIO_PIN_8
#define SSD1306_Reset_Port      GPIOA
#define SSD1306_Reset_Pin       GPIO_PIN_9

#define SSD1306_INCLUDE_FONT_7x10
#define SSD1306_INCLUDE_FONT_16x26

#endif /* __SSD1306_CONF_H__ */
