#!/usr/bin/env python3
  # -*- coding: utf-8 -*-
  """
  科技新闻获取并发送邮件
  GitHub Actions 定时任务
  """

  import os
  import requests
  import smtplib
  from email.mime.text import MIMEText
  from email.mime.multipart import MIMEMultipart
  from email.header import Header
  from datetime import datetime, timedelta
  import feedparser
  import re

  # 从环境变量读取配置
  CONFIG = {
      'email': {
          'from_addr': os.environ.get('EMAIL_FROM', '49560312@qq.com'),
          'to_addr': os.environ.get('EMAIL_TO', '49560312@qq.com'),
          'password': os.environ.get('EMAIL_PASSWORD', ''),
          'smtp_server': 'smtp.qq.com',
          'smtp_port': 465
      }
  }

  def fetch_news():
      """从 RSS 源获取新闻"""
      all_news = []

      # RSS 源列表
      rss_sources = [
          ('36氪', 'https://36kr.com/feed'),
          ('虎嗅', 'https://www.huxiu.com/rss/0.xml'),
          ('爱范儿', 'https://www.ifanr.com/feed'),
          ('少数派', 'https://sspai.com/feed'),
          ('APPSO', 'https://www.ifanr.com/api/feed?category=apso'),
          ('TechWeb', 'https://www.techweb.com.cn/rss.xml'),
          ('极客公园', 'https://www.geekpark.net/rss'),
      ]

      headers = {
          'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
      }

      for source_name, rss_url in rss_sources:
          try:
              print(f"正在获取 {source_name}...")
              feed = feedparser.parse(rss_url, request_headers=headers)

              for entry in feed.entries[:15]:
                  if hasattr(entry, 'published_parsed'):
                      pub_time = datetime(*entry.published_parsed[:6])
                      if datetime.now() - pub_time > timedelta(days=7):
                          continue

                  news_item = {
                      'title': entry.get('title', '无标题'),
                      'link': entry.get('link', ''),
                      'description': clean_html(entry.get('description', entry.get('summary', ''))),
                      'pub_date': entry.get('published', datetime.now().strftime('%Y-%m-%d'))
                  }
                  all_news.append((source_name, news_item))

              print(f"  ✓ {source_name} 获取成功")

          except Exception as e:
              print(f"  ✗ {source_name} 失败: {e}")
              continue

      if not all_news:
          all_news = get_fallback_news()

      return all_news[:10]

  def clean_html(text):
      """清理 HTML 标签"""
      if not text:
          return ''
      text = re.sub(r'<[^>]+>', '', text)
      text = re.sub(r'\s+', ' ', text)
      text = text[:120] + '...' if len(text) > 120 else text
      return text.strip()

  def get_fallback_news():
      """备用新闻"""
      return [
          ('系统消息', {
              'title': '今日科技新闻汇总',
              'link': 'https://www.36kr.com',
              'description': '由于网络原因无法实时获取新闻，请访问 36氪、虎嗅、爱范儿 等网站查看最新资讯。',
              'pub_date': datetime.now().strftime('%Y-%m-%d')
          })
      ]

  def send_email(news_list):
      """发送邮件"""
      try:
          subject = f"📰 每日科技新闻 - {datetime.now().strftime('%Y年%m月%d日')}"

          html_content = f"""
  <!DOCTYPE html>
  <html>
  <head>
      <meta charset="UTF-8">
      <style>
          body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'PingFang SC', sans-serif;
  line-height: 1.6; color: #333; background: #f5f5f5; margin: 0; padding: 20px; }}
          .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden;
  box-shadow: 0 2px 12px rgba(0,0,0,0.1); }}
          .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; }}
          .header h1 {{ margin: 0; font-size: 26px; }}
          .header p {{ margin: 10px 0 0 0; opacity: 0.9; }}
          .news-item {{ padding: 20px; border-bottom: 1px solid #eee; }}
          .news-item:last-child {{ border-bottom: none; }}
          .news-source {{ display: inline-block; font-size: 11px; color: #667eea; background: #eef2ff; padding: 3px 10px;
  border-radius: 20px; font-weight: 500; }}
          .news-title {{ font-size: 17px; font-weight: 600; margin: 10px 0; }}
          .news-title a {{ color: #1a1a1a; text-decoration: none; }}
          .news-title a:hover {{ color: #667eea; }}
          .news-desc {{ font-size: 14px; color: #666; line-height: 1.5; }}
          .footer {{ background: #f8f9fa; padding: 20px; text-align: center; color: #999; font-size: 12px; }}
      </style>
  </head>
  <body>
      <div class="container">
          <div class="header">
              <h1>📰 每日科技新闻</h1>
              <p>{datetime.now().strftime('%Y年%m月%d日 %A')}</p>
          </div>
  """

          for source, news in news_list:
              html_content += f"""
          <div class="news-item">
              <span class="news-source">{source}</span>
              <div class="news-title">
                  <a href="{news.get('link', '#')}">{news.get('title', '无标题')}</a>
              </div>
              <div class="news-desc">{news.get('description', '')}</div>
          </div>
  """

          html_content += f"""
          <div class="footer">
              <p>本邮件由 GitHub Actions 自动生成</p>
              <p>数据来源: 36氪、虎嗅、爱范儿、少数派等</p>
          </div>
      </div>
  </body>
  </html>
  """

          text_content = f"每日科技新闻 - {datetime.now().strftime('%Y年%m月%d日 %A')}\n"
          text_content += "=" * 50 + "\n\n"
          for source, news in news_list:
              text_content += f"【{source}】\n"
              text_content += f"{news.get('title', '无标题')}\n"
              text_content += f"{news.get('description', '')}\n"
              text_content += f"链接: {news.get('link', '#')}\n\n"

          msg = MIMEMultipart('alternative')
          msg['From'] = CONFIG['email']['from_addr']
          msg['To'] = CONFIG['email']['to_addr']
          msg['Subject'] = Header(subject, 'utf-8')

          msg.attach(MIMEText(text_content, 'plain', 'utf-8'))
          msg.attach(MIMEText(html_content, 'html', 'utf-8'))

          with smtplib.SMTP_SSL(CONFIG['email']['smtp_server'], CONFIG['email']['smtp_port']) as server:
              server.login(CONFIG['email']['from_addr'], CONFIG['email']['password'])
              server.sendmail(CONFIG['email']['from_addr'], [CONFIG['email']['to_addr']], msg.as_string())

          print("✓ 邮件发送成功！")
          return True

      except Exception as e:
          print(f"✗ 发送邮件失败: {e}")
          import traceback
          traceback.print_exc()
          return False

  def main():
      print(f"{'='*50}")
      print(f"科技新闻获取任务")
      print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
      print(f"运行环境: GitHub Actions")
      print(f"{'='*50}")

      news_list = fetch_news()
      print(f"获取到 {len(news_list)} 条新闻")

      if news_list:
          send_email(news_list)
      else:
          print("没有获取到新闻")

      print(f"{'='*50}")
      print("任务完成")

  if __name__ == '__main__':
      main()
