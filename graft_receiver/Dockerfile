FROM python:3.13-bookworm

WORKDIR /usr/app

COPY ./swasthya_service.py /usr/app/swasthya-service/
COPY ./pyproject.toml /usr/app/swasthya-service/

RUN curl -fsSL grft.dev/get/gg | sh && dpkg -i gg.deb && rm gg.deb

EXPOSE 80

CMD ["gg", "--modules", "./swasthya-service/"]