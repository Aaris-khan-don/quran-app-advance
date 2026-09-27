---
license: cc0-1.0
source: https://github.com/fawazahmed0/hadith-api
dataset_info:
  features:
  - name: bookname
    dtype: string
  - name: hadithnumber
    dtype: float64
  - name: arabicnumber
    dtype: float64
  - name: text
    dtype: string
  - name: Al-Albani
    dtype: string
  - name: Muhammad Muhyi Al-Din Abdul Hamid
    dtype: string
  - name: Shuaib Al Arnaut
    dtype: string
  - name: Zubair Ali Zai
    dtype: string
  - name: book
    dtype: string
  - name: hadith
    dtype: int64
  - name: section
    dtype: string
  - name: name
    dtype: string
  - name: author
    dtype: string
  - name: language
    dtype: string
  - name: has_sections
    dtype: bool
  - name: direction
    dtype: string
  - name: source
    dtype: string
  - name: comments
    dtype: string
  - name: link
    dtype: string
  - name: linkmin
    dtype: string
  - name: Muhammad Fouad Abd al-Baqi
    dtype: string
  - name: Salim al-Hilali
    dtype: string
  - name: Abu Ghuddah
    dtype: string
  - name: Ahmad Muhammad Shakir
    dtype: string
  - name: Bashar Awad Maarouf
    dtype: string
  splits:
  - name: train
    num_bytes: 349430872
    num_examples: 300090
  download_size: 95807528
  dataset_size: 349430872
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---
