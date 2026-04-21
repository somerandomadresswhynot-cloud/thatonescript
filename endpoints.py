endpoints = {
    'oz': {
        'brand': {
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/brand/by_date'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/brand/categories'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/brand/price_segmentation'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/brand/sellers'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/oz/get/brand'
            }
        },
        'category': {
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/category/by_date'
            },
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/category/brands'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/category/price_segmentation'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/category/sellers'
            },
            'subcategories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/category/subcategories'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/oz/get/category'
            }
        },
        'item': {
            'by_keywords': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/item/{item_id}/by_keywords'
            },
            'balance_by_day': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/item/{item_id}/balance_by_day'
            },
            'balance_by_region': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/item/{item_id}/balance_by_region'
            },
            'by_category': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/item/{item_id}/by_category'
            },
            'sales': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/item/{item_id}/sales'
            }
        },
        'seller': {
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/seller/brands'
            },
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/seller/by_date'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/seller/categories'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/oz/get/seller/price_segmentation'
            }
        },
        'categories': {
            'method': 'GET',
            'url': 'https://mpstats.io/api/oz/get/categories'
        }
    },
    'wb': {
        'brand': {
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/brand/by_date'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/brand/categories'
            },
            'items': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/brand/items'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/brand/sellers'
            },
            'trends': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/brand/trends'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/brand'
            },
            'compare': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/brand/compare'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/brand/price_segmentation'
            }
        },
        'category': {
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/category/by_date'
            },
            'trends': {
                'method': 'GET',
                'url': 'wb/get/category/trends'
            },
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/category/brands'
            },
            'items': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/category/items'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/category/price_segmentation'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/category/sellers'
            },
            'subcategories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/category/subcategories'
            },
            'trends': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/category/trends'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/category'
            },
            'compare': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/category/compare'
            }
        },
        'categories': {
            'method': 'GET',
            'url': 'https://mpstats.io/api/wb/get/categories'
        },
        'item': {
            'balance_by_day': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/balance_by_day'
            },
            'balance_by_region': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/balance_by_region'
            },
            'balance_by_size': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/balance_by_size'
            },
            'by_category': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/by_category'
            },
            'by_keywords': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/by_keywords'
            },
            'comments': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/comments'
            },
            'full_page': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/full_page'
            },
            'full_page_versions': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/full_page/versions'
            },
            'identical': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/identical'
            },
            'identical_wb': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/identical_wb'
            },
            'in_similar': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/in_similar'
            },
            'sales': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/sales'
            },
            'sales_by_region': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/sales_by_region'
            },
            'sales_by_size': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/sales_by_size'
            },
            'similar': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/item/{sku}/similar'
            }
        },
        'seller': {
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/seller/brands'
            },
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/seller/by_date'
            },
            'items': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/seller/items'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/seller/price_segmentation'
            },
            'trends': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/seller/trends'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/seller'
            },
            'compare': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/seller/compare'
            }
        },
        'subject': {
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/brands'
            },
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/by_date'
            },
            'by_keywords': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/by_keywords'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/categories'
            },
            'geography': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/geography'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/sellers'
            },
            'similar': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/similar'
            },
            'trends': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subject/trends'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/subject'
            },
            'compare': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/subject/compare'
            }
        },
        'similar': {
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/similar/brands'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/similar/categories'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/similar/price_segmentation'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/similar/sellers'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/similar'
            }
        },
        'identical': {
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/identical/brands'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/identical/categories'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/identical/price_segmentation'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/identical/sellers'
            },
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/wb/get/identical'
            }
        },
        'in_similar': {
            'general': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/in_similar'
            },
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/in_similar/brands'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/in_similar/categories'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/in_similar/price_segmentation'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/in_similar/sellers'
            }
        },
        'ds': {
            'category': {
                'annual': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/category/annual'
                },
                'trend': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/category/trend'
                },
                'weekly': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/category/weekly'
                },
                'yhat': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/category/yhat'
                }
            },
            'subject': {
                'annual': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/subject/annual'
                },
                'trend': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/subject/trend'
                },
                'weekly': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/subject/weekly'
                },
                'yhat': {
                    'method': 'GET',
                    'url': 'https://mpstats.io/api/wb/get/ds/subject/yhat'
                }
            }
        },
        'subjects': {
            'promotion_analysis': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subjects/promotion-analysis'
            },
            'select': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/wb/get/subjects/select'
            }
        }
    },
    'ym': {
        'category': {
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/ym/get/category'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/category/categories'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/category/sellers'
            },
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/category/brands'
            },
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/category/by_date'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/category/price_segmentation'
            },
            'compare': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/ym/get/category/compare'
            }
        },
        'brand': {
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/ym/get/brand'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/brand/categories'
            },
            'sellers': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/brand/sellers'
            },
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/brand/by_date'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/brand/price_segmentation'
            },
            'compare': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/ym/get/brand/compare'
            }
        },
        'seller': {
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/ym/get/seller'
            },
            'categories': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/seller/categories'
            },
            'brands': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/seller/brands'
            },
            'by_date': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/seller/by_date'
            },
            'price_segmentation': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/seller/price_segmentation'
            },
            'compare': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/ym/get/seller/compare'
            }
        },
        'item': {
            'sales': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/ym/get/item/{id}/sales'
            }
        }
    }
}
