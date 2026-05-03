const app = getApp()

Page({
  data: {
    book: null,
    loading: true,
    matchingStats: null,
    similarBooks: [],
    showBuyDialog: false,
    showRentDialog: false,
    transactionType: 'SALE',
    rentalDays: 30
  },

  onLoad(options) {
    if (!options.id) {
      wx.showToast({ title: '参数错误', icon: 'none' })
      setTimeout(() => wx.navigateBack(), 1500)
      return
    }
    this.bookId = options.id
    this.loadBookDetail()
  },

  onShow() {
    if (this.bookId) {
      this.loadBookDetail()
    }
  },

  async loadBookDetail() {
    this.setData({ loading: true })

    try {
      const result = await app.request({
        url: `/books/${this.bookId}`
      })

      this.setData({
        book: result.book,
        matchingStats: result.matching_stats,
        loading: false
      })

      this.loadSimilarBooks()
    } catch (e) {
      this.setData({ loading: false })
      wx.showToast({
        title: e || '加载失败',
        icon: 'none'
      })
    }
  },

  async loadSimilarBooks() {
    try {
      const result = await app.request({
        url: `/recommendations/similar/${this.bookId}?limit=6`
      })

      this.setData({
        similarBooks: result.similar_books || []
      })
    } catch (e) {
      console.log('加载相似书籍失败', e)
    }
  },

  onTapBuy() {
    const { book } = this.data
    if (!book.can_sell) {
      wx.showToast({ title: '该书籍不支持出售', icon: 'none' })
      return
    }
    this.setData({
      showBuyDialog: true,
      transactionType: 'SALE'
    })
  },

  onTapRent() {
    const { book } = this.data
    if (!book.can_rent) {
      wx.showToast({ title: '该书籍不支持借阅', icon: 'none' })
      return
    }
    this.setData({
      showRentDialog: true,
      transactionType: 'RENTAL'
    })
  },

  onRentalDaysChange(e) {
    const index = e.detail.value
    const daysOptions = [7, 15, 30, 60, 90]
    this.setData({
      rentalDays: daysOptions[index]
    })
  },

  async confirmTransaction() {
    const { book, transactionType, rentalDays } = this.data

    wx.showLoading({ title: '创建交易中...' })

    try {
      const data = {
        book_id: book.id,
        type: transactionType
      }

      if (transactionType === 'RENTAL') {
        data.rental_days = rentalDays
      }

      const result = await app.request({
        url: '/transactions',
        method: 'POST',
        data
      })

      wx.hideLoading()

      this.setData({
        showBuyDialog: false,
        showRentDialog: false
      })

      wx.showModal({
        title: '交易创建成功',
        content: '请等待卖家确认，确认后可通过快递柜交接',
        showCancel: false,
        success: () => {
          wx.redirectTo({
            url: `/pages/transaction/detail/detail?id=${result.transaction.id}`
          })
        }
      })

    } catch (e) {
      wx.hideLoading()
      wx.showToast({
        title: e || '创建失败',
        icon: 'none'
      })
    }
  },

  onCloseDialog() {
    this.setData({
      showBuyDialog: false,
      showRentDialog: false
    })
  },

  onTapSimilarBook(e) {
    const bookId = e.currentTarget.dataset.id
    this.bookId = bookId
    wx.navigateTo({
      url: `/pages/book/detail/detail?id=${bookId}`
    })
  },

  onContactSeller() {
    const { book } = this.data
    if (book.owner?.phone) {
      wx.makePhoneCall({
        phoneNumber: book.owner.phone
      })
    } else {
      wx.showToast({
        title: '卖家未公开联系方式',
        icon: 'none'
      })
    }
  },

  onShareAppMessage() {
    const { book } = this.data
    return {
      title: book?.title || '二手书推荐',
      path: `/pages/book/detail/detail?id=${this.bookId}`
    }
  }
})
