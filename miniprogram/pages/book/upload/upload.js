const app = getApp()

Page({
  data: {
    formData: {
      title: '',
      author: '',
      publisher: '',
      publish_date: '',
      edition: '',
      isbn: '',
      original_price: '',
      condition: 'GOOD',
      condition_description: '',
      category: '',
      description: '',
      can_sell: true,
      can_rent: true
    },
    suggestedPrice: null,
    rentalPrice: null,
    priceBreakdown: null,
    coverImage: '',
    images: [],
    ocrResult: null,
    ocrLoading: false,
    submitting: false,
    conditionOptions: [
      { value: 'NEW', label: '全新', desc: '无任何使用痕迹' },
      { value: 'LIKE_NEW', label: '几乎全新', desc: '仅翻阅过几次' },
      { value: 'GOOD', label: '良好', desc: '有轻微使用痕迹' },
      { value: 'FAIR', label: '一般', desc: '有明显使用痕迹' },
      { value: 'POOR', label: '较差', desc: '有破损或笔记' }
    ],
    categoryOptions: [
      '教材', '参考书', '小说', '文学', '历史', '哲学', '经济', '管理', '计算机', '英语', '其他'
    ]
  },

  onLoad(options) {
    if (options.isbn) {
      this.setData({
        'formData.isbn': options.isbn
      })
    }
  },

  onTapOCR() {
    const that = this
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success(res) {
        const tempFilePath = res.tempFiles[0].tempFilePath
        that.uploadAndRecognize(tempFilePath)
      }
    })
  },

  async uploadAndRecognize(filePath) {
    this.setData({ ocrLoading: true })
    
    wx.showLoading({ title: '识别中...' })
    
    try {
      const result = await app.uploadFile({
        url: '/books/ocr/recognize',
        filePath: filePath,
        name: 'image'
      })
      
      if (result.data) {
        this.setData({
          ocrResult: result.data,
          coverImage: filePath
        })
        
        const data = result.data
        const formUpdates = {}
        
        if (data.title) formUpdates['formData.title'] = data.title
        if (data.author) formUpdates['formData.author'] = data.author
        if (data.publisher) formUpdates['formData.publisher'] = data.publisher
        if (data.isbn) formUpdates['formData.isbn'] = data.isbn
        if (data.edition) formUpdates['formData.edition'] = data.edition
        
        this.setData(formUpdates)
        
        wx.showToast({
          title: '识别成功',
          icon: 'success'
        })
      }
    } catch (e) {
      wx.showToast({
        title: e || '识别失败',
        icon: 'none'
      })
    } finally {
      wx.hideLoading()
      this.setData({ ocrLoading: false })
    }
  },

  onInputChange(e) {
    const field = e.currentTarget.dataset.field
    const value = e.detail.value
    this.setData({
      [`formData.${field}`]: value
    })
    
    if (field === 'original_price' && value) {
      this.calculatePrice()
    }
  },

  onConditionChange(e) {
    const index = e.detail.value
    const condition = this.data.conditionOptions[index].value
    this.setData({
      'formData.condition': condition
    })
    this.calculatePrice()
  },

  onCategoryChange(e) {
    const index = e.detail.value
    const category = this.data.categoryOptions[index]
    this.setData({
      'formData.category': category
    })
  },

  onSwitchChange(e) {
    const field = e.currentTarget.dataset.field
    const value = e.detail.value
    this.setData({
      [`formData.${field}`]: value
    })
  },

  async calculatePrice() {
    const { formData } = this.data
    
    if (!formData.original_price) {
      return
    }
    
    try {
      const result = await app.request({
        url: '/books/price/calculate',
        method: 'POST',
        data: {
          original_price: parseFloat(formData.original_price),
          condition: formData.condition,
          publish_date: formData.publish_date
        }
      })
      
      if (result.data) {
        this.setData({
          suggestedPrice: result.data.suggested_price,
          rentalPrice: result.data.rental_price,
          priceBreakdown: result.data
        })
      }
    } catch (e) {
      console.log('价格计算失败', e)
    }
  },

  onChooseImage() {
    const that = this
    const count = 9 - this.data.images.length
    
    if (count <= 0) {
      wx.showToast({ title: '最多上传9张', icon: 'none' })
      return
    }
    
    wx.chooseMedia({
      count: count,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success(res) {
        const newImages = res.tempFiles.map(f => f.tempFilePath)
        that.setData({
          images: [...that.data.images, ...newImages]
        })
      }
    })
  },

  onDeleteImage(e) {
    const index = e.currentTarget.dataset.index
    const images = [...this.data.images]
    images.splice(index, 1)
    this.setData({ images })
  },

  async onSubmit() {
    const { formData, suggestedPrice, rentalPrice } = this.data
    
    if (!formData.title) {
      wx.showToast({ title: '请输入书名', icon: 'none' })
      return
    }
    
    if (!formData.original_price) {
      wx.showToast({ title: '请输入原价', icon: 'none' })
      return
    }
    
    if (!formData.can_sell && !formData.can_rent) {
      wx.showToast({ title: '至少选择一种交易方式', icon: 'none' })
      return
    }
    
    this.setData({ submitting: true })
    wx.showLoading({ title: '发布中...' })
    
    try {
      const submitData = {
        ...formData,
        original_price: parseFloat(formData.original_price),
        cover_image: this.data.coverImage
      }
      
      if (suggestedPrice) {
        submitData.suggested_price = suggestedPrice
      }
      if (rentalPrice) {
        submitData.rental_price = rentalPrice
      }
      
      const result = await app.request({
        url: '/books',
        method: 'POST',
        data: submitData
      })
      
      wx.hideLoading()
      
      wx.showToast({
        title: '发布成功',
        icon: 'success'
      })
      
      setTimeout(() => {
        wx.navigateBack()
      }, 1500)
      
    } catch (e) {
      wx.hideLoading()
      wx.showToast({
        title: e || '发布失败',
        icon: 'none'
      })
    } finally {
      this.setData({ submitting: false })
    }
  }
})
